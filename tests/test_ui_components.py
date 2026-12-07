"""Contratos del acabado de producto: presentación segura y navegación sin ejecutar."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(UI, "Dependencias UI opcionales")
class ProductComponentsTest(unittest.TestCase):
    def test_aviso_escapa_contenido_y_conserva_semantica_accesible(self):
        from dashboard.ui import aviso
        with patch("dashboard.ui.st.markdown") as mostrar:
            aviso("<script>título</script>", '<img src=x onerror="alert(1)">', tono="error")
            html = mostrar.call_args.args[0]
            self.assertIn('role="alert"', html)
            self.assertIn("soc-tone-error", html)
            self.assertNotIn("<script>", html)
            self.assertNotIn("<img", html)
            aviso("Información", "Texto", tono='desconocido" onclick="x')
            html = mostrar.call_args.args[0]
            self.assertIn("soc-tone-neutral", html)
            self.assertIn('role="status"', html)

    def test_panel_es_nativo_y_no_oculta_errores_de_sus_resultados(self):
        from dashboard.ui import panel
        with patch("dashboard.ui.st.container") as contenedor, patch("dashboard.ui.seccion"):
            with self.assertRaisesRegex(ValueError, "fixture"):
                with panel("Resultados") as nativo:
                    self.assertIs(nativo, contenedor.return_value.__enter__.return_value)
                    raise ValueError("fixture")
            contenedor.assert_called_once_with()

    def test_panel_acciones_admite_iconos_repetidos_sin_claves_duplicadas(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string('''
from dashboard.ui import panel_acciones
panel_acciones([("Primera vista", "sessions.py", "folder_open"),
                ("Segunda vista", "evidence.py", "folder_open")], prefijo="fixture")
''').run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(len(app.button), 2)
    def test_monitor_clasifica_causas_reales_sin_inferir_por_texto_generico(self):
        from dashboard.capture import estado_error
        from sensor.client import SensorUnavailable
        for causa, esperado in ((PermissionError("fixture"), "sin_permisos"), (TimeoutError("fixture"), "sin_respuesta"),
                                (FileNotFoundError("fixture"), "no_disponible")):
            error = SensorUnavailable("Mensaje público del cliente")
            error.__cause__ = causa
            self.assertEqual(estado_error(error), esperado)
        self.assertEqual(estado_error(SensorUnavailable("Revisa servicio y permisos")), "no_disponible")
        self.assertEqual(estado_error(ValueError("Usuario no autorizado para este sensor.")), "sin_permisos")

    def test_timeout_visual_solo_con_fin_y_plazo_confirmados(self):
        from dashboard.capture import estado_presentado, segundos
        estado = {"state": "finalizado", "duration": 30, "elapsed_seconds": 30.5, "ended_utc": "2026-12-02T12:00:00Z"}
        self.assertEqual(estado_presentado(estado), "timeout")
        for cambio in ({"state": "error"}, {"state": "detenido"}, {"elapsed_seconds": None}, {"ended_utc": None}):
            self.assertNotEqual(estado_presentado({**estado, **cambio}), "timeout")
        for valor in (None, float("nan"), -1, True):
            self.assertEqual(segundos(valor), "N/D")
        self.assertEqual(segundos(0), "0 s")

    def test_monitor_limpiar_refrescar_y_consola_no_modifican_sesion(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.demo import crear_demostracion
        from evaluation.store import Store
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LAB_DIR": tmp}):
            store = Store()
            s = crear_demostracion(store)
            before = store.get(s["id"])
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            app.session_state["sesion_activa"] = s["id"]
            app.switch_page("pages/4_Monitor_en_vivo.py").run()
            next(x for x in app.selectbox if x.label == "Fuente del monitor").set_value("Sesión almacenada").run()
            next(x for x in app.text_input if x.label == "Filtrar por IP de origen o destino").set_value("SIN_COINCIDENCIAS").run()
            next(x for x in app.selectbox if x.label == "Filtrar por protocolo").set_value("TCP").run()
            next(b for b in app.button if b.label == "Limpiar filtros").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(next(t.value for t in app.text_input if t.label == "Filtrar por IP de origen o destino"), "")
            self.assertEqual(next(s.value for s in app.selectbox if s.label == "Filtrar por protocolo"), "Todos")
            next(x for x in app.radio if x.label == "Presentación del tráfico").set_value("Consola").run()
            self.assertTrue(app.code)
            self.assertTrue(any("SOLO LECTURA" in x.value for x in app.markdown))
            next(b for b in app.button if b.label == "Actualizar ahora").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["monitor_presentacion"], "Consola")
            self.assertEqual(app.session_state["sesion_activa"], s["id"])
            self.assertEqual(store.get(s["id"]), before)

    def test_panorama_distingue_fuente_vacia_y_filtro_sin_coincidencias(self):
        from dashboard.ui import panorama_dashboard
        with patch("dashboard.ui.st.markdown") as mostrar:
            panorama_dashboard("Registros sintéticos", 17, 0)
            html = mostrar.call_args.args[0]
            self.assertIn("Sin coincidencias en la selección", html)
            self.assertIn("0 de 17 eventos", html)
            self.assertIn("Registros sintéticos", html)
            self.assertIn("Sin fecha utilizable", html)
            self.assertNotIn("Monitoreo activo", html)
            panorama_dashboard("Sin verificar", 0, 0)
            self.assertIn("Fuente sin eventos", mostrar.call_args.args[0])

    def test_dashboard_actividad_y_kpis_siguen_filtros_sin_alterar_datos(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LAB_DIR": tmp}):
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            self.assertFalse(app.exception)
            self.assertTrue(any("Actividad reciente" in x.value for x in app.markdown))
            self.assertTrue(any("Acciones rápidas" in x.value for x in app.markdown))
            self.assertIn("Actividad", app.dataframe[0].value.columns)
            next(x for x in app.text_input if x.label == "Buscar IP, firma o protocolo").set_value("SIN_COINCIDENCIAS").run()
            self.assertFalse(app.exception)
            kpis = next(x.value for x in app.markdown if 'class="soc-kpis"' in x.value)
            self.assertEqual(kpis.count("<strong>0</strong>"), 4)
            self.assertFalse(app.get("plotly_chart"))

    def test_tabla_de_metricas_muestra_nd_y_conserva_el_denominador(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string('''
from dashboard.ui import _tabla_metricas
_tabla_metricas([{"Métrica": "Muestra", "Valor (%)": None, "Numerador": 0, "Denominador": 0}])
''').run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.dataframe[0].value.iloc[0]["Valor (%)"], "N/D")
        self.assertEqual(app.dataframe[0].value.iloc[0]["Denominador"], 0)

    def test_badge_escapa_texto_y_restringe_tono(self):
        from dashboard.ui import chip_html
        html = chip_html('<img src=x onerror="alert(1)">', 'error" onclick="alert(1)')
        self.assertIn("soc-tone-neutral", html)
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)
        self.assertNotIn('class="soc-chip soc-tone-error" onclick', html)

    def test_estado_desconocido_no_afirma_actividad(self):
        from dashboard.ui import estado_monitor
        with patch("dashboard.ui.st.markdown") as mostrar:
            estado_monitor("desconocido", "<script>detalle</script>")
        html = mostrar.call_args.args[0]
        self.assertIn("Estado sin verificar", html)
        self.assertNotIn("Monitoreo activo", html)
        self.assertNotIn("<script>", html)

    def test_estados_controlados_conservan_significado(self):
        from dashboard.ui import estado_monitor
        for estado, titulo in (("activo", "Monitoreo activo"), ("detenido", "Monitoreo detenido"),
                               ("error", "requiere atención"), ("no_disponible", "Controlador no disponible")):
            with self.subTest(estado=estado), patch("dashboard.ui.st.markdown") as mostrar:
                estado_monitor(estado, "Datos del controlador")
                self.assertIn(titulo, mostrar.call_args.args[0])

    def test_accesos_rapidos_preservan_sesion_y_no_ejecutan_captura(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.store import Store
        from evaluation.demo import crear_demostracion
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LAB_DIR": tmp}):
            store = Store()
            s = crear_demostracion(store)
            before = store.get(s["id"])
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            app.session_state["sesion_activa"] = s["id"]
            app.run()
            for etiqueta in ("Monitorear", "Explorar inventario", "Preparar pruebas", "Ver evidencias"):
                app.switch_page("overview.py").run()
                next(b for b in app.button if b.label == etiqueta).click().run()
                self.assertFalse(app.exception)
                self.assertFalse(app.error)
                self.assertEqual(app.session_state["sesion_activa"], s["id"])
            app.switch_page("session_inventory.py").run()
            next(b for b in app.button if b.label == "Autorizar pruebas").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["sesion_activa"], s["id"])
            self.assertEqual(store.get(s["id"]), before)


if __name__ == "__main__":
    unittest.main()
