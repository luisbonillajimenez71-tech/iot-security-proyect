"""Distribuciones y navegación SOC: datos observados, sin redes ni sensores."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(UI, "Requiere dependencias de interfaz")
class SocChartTest(unittest.TestCase):
    def test_dona_conserva_cantidades_colores_y_denominador(self):
        from dashboard.ui import figura_dona, COLORES
        datos = {"Alta": 3, "Media": 1, "Baja": 0}
        figura = figura_dona(datos)
        trace = figura.data[0]
        self.assertEqual(list(trace.labels), ["Alta", "Media"])
        self.assertEqual(list(trace.values), [3, 1])
        self.assertEqual(list(trace.marker.colors), [COLORES["Alta"], COLORES["Media"]])
        self.assertGreater(trace.hole, 0)
        self.assertLess(trace.hole, 1)
        self.assertIn("%{percent:.1%}", trace.hovertemplate)
        self.assertEqual(sum(trace.values), 4)
        self.assertEqual(datos, {"Alta": 3, "Media": 1, "Baja": 0})

    def test_sin_distribucion_no_inventa_segmentos(self):
        from dashboard.ui import figura_dona, figura_ranking
        for datos in ({}, {"TCP": 0}, {"UDP": float("nan")}, {"TCP": float("inf")}, {"TCP": -1}):
            self.assertIsNone(figura_dona(datos))
            self.assertIsNone(figura_ranking(datos))

    def test_top_conserva_porcentaje_del_total_sin_recortar_denominador(self):
        from dashboard.ui import figura_ranking
        figura = figura_ranking({"A": 8, "B": 2, "C": 10}, limite=1)
        self.assertEqual(list(figura.data[0].x), [10])
        self.assertEqual(list(figura.data[0].y), ["C"])
        self.assertEqual(figura.data[0].customdata[0][0], 50)

    def test_mapa_solo_contiene_pares_y_conteos_observados(self):
        from dashboard.communications import figura_comunicaciones

        pares = [
            {"Origen": "192.0.2.1", "Destino": "192.0.2.2", "Protocolo": "TCP", "Registros": 7},
            {"Origen": "192.0.2.2", "Destino": "192.0.2.1", "Protocolo": "UDP", "Registros": 2},
            {"Origen": "192.0.2.1", "Destino": None, "Protocolo": "TCP", "Registros": 10},
        ]
        mapa = figura_comunicaciones(pares)
        self.assertEqual(len(mapa.data), 3)  # Un enlace, su ayuda y los nodos.
        self.assertSetEqual(set(mapa.data[-1].text), {"192.0.2.1", "192.0.2.2"})
        self.assertEqual(list(mapa.data[-1].customdata), [9, 9])
        self.assertIn("192.0.2.1 → 192.0.2.2 · TCP: 7", mapa.data[-2].customdata[0])
        self.assertIn("192.0.2.2 → 192.0.2.1 · UDP: 2", mapa.data[-2].customdata[0])
        self.assertIsNone(figura_comunicaciones(pares[-1:]))

    def test_tarjetas_escapan_texto_y_conservan_valores_grandes(self):
        from dashboard.ui import indicadores, AZUL
        with patch("dashboard.ui.st.markdown") as mostrar:
            indicadores([("<script>alerta</script>", 123456789, "<img src=x>", AZUL)])
        html = mostrar.call_args.args[0]
        self.assertIn("123 456 789", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img", html)
        self.assertIn("<svg", html)


@unittest.skipUnless(UI, "Requiere dependencias de interfaz")
class SocPageTest(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {"LAB_DIR": tmp.name})
        env.start()
        self.addCleanup(env.stop)

    def test_dashboard_donas_respetan_filtros_y_vacio(self):
        app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
        self.assertFalse(app.exception)
        figuras = [json.loads(c.proto.spec) for c in app.get("plotly_chart")]
        donas = [f for f in figuras if f["data"][0]["type"] == "pie"]
        self.assertEqual(len(donas), 2)
        self.assertNotIn("Info", donas[0]["data"][0]["labels"])
        severidad = next(x for x in app.multiselect if x.label == "Severidad")
        severidad.set_value(["Info"]).run()
        self.assertFalse(app.exception)
        figuras = [json.loads(c.proto.spec) for c in app.get("plotly_chart")]
        dona = next(f for f in figuras if f["data"][0]["type"] == "pie")
        self.assertEqual(dona["data"][0]["labels"], ["Info"])
        self.assertTrue(all(v == "Info" for v in app.dataframe[0].value["Severidad"]))
        next(x for x in app.text_input if x.label == "Buscar IP, firma o protocolo").set_value("SIN_COINCIDENCIAS").run()
        self.assertFalse(app.exception)
        self.assertFalse(app.get("plotly_chart"))
        self.assertTrue(any("Sin eventos en esta selección" in m.value for m in app.markdown))

    def test_el_acceso_del_dashboard_abre_gemini_sin_consultar_al_proveedor(self):
        with patch("analizador_ia.analizar_evento") as proveedor:
            app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            next(b for b in app.button if b.label == "Abrir análisis con Gemini").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["dashboard_vista"], "Análisis con IA")
            proveedor.assert_not_called()

    def test_resumen_de_sesion_sin_registros_y_estado_separado(self):
        from evaluation.store import Store

        store = Store()
        sesion = store.create("Evaluación pendiente", "sintetica")
        with patch("dashboard.capture.consultar", return_value=({"state": "activo"}, None)):
            app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            next(r for r in app.radio if r.label == "Selecciona:").set_value("Sesión de evaluación").run()
        self.assertFalse(app.exception)
        cabecera = next(m.value for m in app.markdown if "soc-dashboard-overview" in m.value)
        self.assertIn(sesion["id"][:8], cabecera)
        self.assertIn("Registros sintéticos", cabecera)
        self.assertIn("Captura activa", cabecera)
        self.assertIn("Fuente sin eventos", cabecera)
        self.assertTrue(any("0 ejecuciones" in m.value for m in app.markdown))
        self.assertFalse(app.get("plotly_chart"))
        self.assertEqual(store.get(sesion["id"]), sesion)

    def test_siguiente_paso_por_estado_y_navegacion_conserva_sesion(self):
        from dashboard.navigation import siguiente_paso
        from evaluation.demo import crear_demostracion
        from evaluation.store import Store
        self.assertEqual(siguiente_paso(None), 0)
        self.assertEqual(siguiente_paso({"inventario": [], "runs": []}), 1)
        self.assertEqual(siguiente_paso({"inventario": ["fixture"], "runs": []}), 2)
        self.assertEqual(siguiente_paso({"runs": ["fixture"]}), 3)
        self.assertEqual(siguiente_paso({"estado": "ejecutando", "runs": ["fixture"]}), 1)
        s = crear_demostracion(Store())
        app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
        app.session_state["sesion_activa"] = s["id"]
        app.run()
        boton = next(b for b in app.button if b.label == "Siguiente paso: Consultar y exportar resultados")
        boton.click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["sesion_activa"], s["id"])
        self.assertTrue(any(b.label == "Preparar paquete ZIP con SHA-256" for b in app.button))


if __name__ == "__main__":
    unittest.main()
