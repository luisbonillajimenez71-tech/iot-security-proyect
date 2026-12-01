"""Regresiones de presentación; sin Gemini, sensores ni conexiones de campo.

Se omiten si no están instaladas las dependencias opcionales del dashboard.
"""
import importlib.util
from pathlib import Path
import tempfile
import types
import sys
import unittest
from unittest.mock import patch

DEPENDENCIAS = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(DEPENDENCIAS, "Requiere dependencias del dashboard")
class TemporalEvidenceTest(unittest.TestCase):
    def test_solo_cuenta_marcas_validas_y_no_rellena_huecos(self):
        from dashboard.ui import serie_temporal
        datos = [{"timestamp": t} for t in (
            "2026-11-30T10:00:00Z", "2026-11-30T10:00:40Z",
            "2026-11-30T10:05:00Z", None, "fecha inválida",
        )]
        serie = serie_temporal(datos)
        self.assertEqual(serie["Eventos"].tolist(), [2, 1])
        self.assertEqual(len(serie), 2)
        self.assertEqual(serie["Hora"].iloc[0].hour, 6)

    def test_sin_datos_no_inventa_actividad(self):
        from dashboard.ui import serie_temporal
        self.assertTrue(serie_temporal([]).empty)
        self.assertTrue(serie_temporal([{"timestamp": "inválida"}]).empty)

    def test_fechas_iso_con_precision_y_zonas_distintas(self):
        from dashboard.ui import serie_temporal
        serie = serie_temporal([
            {"timestamp": "2026-11-30T10:00:00Z"},
            {"timestamp": "2026-11-30T06:00:00.123456-04:00"},
        ])
        self.assertEqual(serie["Eventos"].tolist(), [2])

    def test_sinteticos_no_se_grafican(self):
        from dashboard.ui import actividad_temporal
        with patch("dashboard.ui.st"), patch("dashboard.ui.vacio") as vacio:
            with patch("dashboard.ui.serie_temporal") as serie:
                actividad_temporal([{"timestamp": "2026-11-30T10:00:00Z"}], reales=False)
                serie.assert_not_called()
                vacio.assert_called_once()

    def test_estado_archivo_no_afirma_sensor_activo(self):
        from dashboard.ui import evidencia_archivo
        with tempfile.TemporaryDirectory() as td:
            ruta = Path(td) / "registro.json"
            self.assertEqual(evidencia_archivo(ruta)[0], "Sin archivo")
            ruta.write_bytes(b"")
            self.assertEqual(evidencia_archivo(ruta)[0], "Archivo vacío")
            ruta.write_bytes(b"{}\n")
            estado, detalle = evidencia_archivo(ruta)
            self.assertEqual(estado, "Archivo disponible")
            self.assertIn("Última escritura", detalle)
            self.assertNotIn("activo", estado.lower())

    def test_permiso_denegado_es_estado_no_accesible(self):
        from dashboard.ui import evidencia_archivo
        with patch("dashboard.ui.Path.stat", side_effect=PermissionError):
            self.assertEqual(evidencia_archivo("ficticio")[0], "No accesible")


@unittest.skipUnless(DEPENDENCIAS, "Requiere dependencias del dashboard")
class DashboardFlowTest(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.stack = __import__("contextlib").ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("dashboard.pruebas_locales.listar_pruebas", return_value=[]))
        self.stack.enter_context(patch("simulator.monitor_vivo.REGISTRO", Path("AUDIT_NO_TRAFFIC")))
        self.stack.enter_context(patch("simulator.alertas_vivo.REGISTRO_IDS", Path("AUDIT_NO_IDS")))
        self.stack.enter_context(patch("simulator.monitor_vivo.leer_trafico", return_value=[]))

    def assert_sin_excepciones(self, app):
        self.assertEqual([x.message for x in app.exception], [])
        self.assertEqual([x.value for x in app.error], [])

    def test_navegacion_y_filtro_sin_datos(self):
        app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        self.assert_sin_excepciones(app)
        self.assertEqual(len(app.dataframe[0].value), 15)
        busqueda = next(x for x in app.text_input if x.label == "Buscar IP, firma o protocolo")
        busqueda.set_value("IP_QUE_NO_EXISTE").run()
        self.assert_sin_excepciones(app)
        self.assertEqual(len(app.dataframe[0].value), 0)

    def test_correlacion_accesible_sin_configurar_campo(self):
        app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        app.switch_page("pages/5_Correlacion_IDS.py").run()
        self.assert_sin_excepciones(app)
        self.assertEqual(len(app.get("file_uploader")), 1)
        self.assertFalse(any(x.label == "Subred autorizada" for x in app.text_input))

    def test_modulos_sin_archivos_ni_clave(self):
        for pagina in (
            "1_Simulacion_IA.py", "2_Pruebas_de_campo.py", "3_Inventario_IoT.py",
            "4_Monitor_en_vivo.py", "5_Correlacion_IDS.py",
        ):
            with self.subTest(pagina=pagina):
                app = self.AppTest.from_file(str(ROOT / "dashboard/pages" / pagina)).run(timeout=20)
                self.assert_sin_excepciones(app)

    def test_inventario_acepta_subred_equivalente(self):
        with patch("dashboard.pruebas_locales.listar_pruebas", return_value=["AUDIT-01"]), \
             patch("dashboard.pruebas_locales.verificar_prueba", return_value=[]), \
             patch("simulator.inventario.generar_inventario", return_value={
                 "subred": "192.168.1.0/24", "total_dispositivos": 0, "total_eventos": 0,
                 "dispositivos": [], "avisos": [],
             }):
            app = self.AppTest.from_file(str(ROOT / "dashboard/pages/3_Inventario_IoT.py")).run(timeout=20)
            app.text_input[0].set_value("192.168.1.8/24").run()
            next(x for x in app.button if x.label == "Generar inventario").click().run()
            self.assert_sin_excepciones(app)
            self.assertFalse(any("configuración cambió" in x.value for x in app.info))
            self.assertTrue(any("SHA-256" in x.value for x in app.success))

    def test_simulacion_y_descargas_sin_gemini(self):
        plan = {"modelo": "simulado", "cantidad": 5, "complejidad": "intermedia",
                "segundos_generacion": 0, "casos": [
                    {"case_id": f"CASO-{i}", "escenario": e, "nombre": e}
                    for i, e in enumerate(["SIM-01", "SIM-02", "SIM-03", "SIM-04", "SIM-05"])
                ]}
        with patch("simulator.generador_ia.generar_plan", return_value=plan):
            app = self.AppTest.from_file(str(ROOT / "dashboard/pages/1_Simulacion_IA.py")).run(timeout=20)
            next(x for x in app.button if x.label == "Generar plan con inteligencia artificial").click().run()
            next(x for x in app.button if x.label == "Ejecutar simulación offline").click().run()
            self.assert_sin_excepciones(app)
            self.assertEqual(len(app.get("download_button")), 2)
            self.assertEqual(len(app.get("plotly_chart")), 1)
            self.assertEqual(app.session_state["sim_resultado"]["metricas"]["total"], 5)

    def test_analisis_ia_se_solicita_solo_al_pulsar(self):
        from unittest.mock import Mock
        ia = types.ModuleType("analizador_ia")
        ia.analizar_evento = Mock(return_value="Recomendación de prueba sin conexión externa.")
        config = types.ModuleType("configuracion")
        config.GEMINI_MODEL = "modelo-simulado"
        # Restaurar únicamente estos dos módulos: patch.dict(sys.modules) también
        # retiraría extensiones nativas cargadas por AppTest durante la prueba.
        anteriores = {n: sys.modules.get(n) for n in ("analizador_ia", "configuracion")}
        sys.modules["analizador_ia"] = ia
        sys.modules["configuracion"] = config
        try:
            app = self.AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
            ia.analizar_evento.assert_not_called()
            next(x for x in app.button if x.label == "Analizar y recomendar mitigación").click().run()
            self.assert_sin_excepciones(app)
            ia.analizar_evento.assert_called_once()
            resumen, modelo = ia.analizar_evento.call_args.args
            self.assertIsNone(modelo)  # El adaptador resuelve el modelo configurado al solicitar IA.
            self.assertEqual(resumen["origen"], "equipo de origen")
        finally:
            for nombre, anterior in anteriores.items():
                if anterior is None:
                    sys.modules.pop(nombre, None)
                else:
                    sys.modules[nombre] = anterior

    def test_monitor_con_registros_simulados_y_descargas(self):
        with tempfile.TemporaryDirectory() as td:
            registro = Path(td) / "trafico.log"
            ids = Path(td) / "eve.json"
            registro.write_text("fixture local", encoding="utf-8")
            ids.write_text("fixture local", encoding="utf-8")
            trafico = [{"hora": "2026-11-30 10:00:00", "origen": "192.0.2.1",
                        "destino": "198.51.100.1", "puerto_origen": "50000",
                        "puerto_destino": "80", "protocolo": "TCP"}]
            alertas = [{"fecha": "2026-11-30T14:00:00Z", "origen": "192.0.2.1",
                        "destino": "198.51.100.1", "puerto": 80, "protocolo": "TCP",
                        "firma": "Alerta sintética", "sid": 1000001, "categoria": "Prueba", "severidad": 1}]
            with patch("simulator.monitor_vivo.REGISTRO", registro), \
                 patch("simulator.alertas_vivo.REGISTRO_IDS", ids), \
                 patch("simulator.monitor_vivo.leer_trafico", return_value=trafico), \
                 patch("simulator.alertas_vivo.leer_alertas", return_value=alertas):
                app = self.AppTest.from_file(str(ROOT / "dashboard/pages/4_Monitor_en_vivo.py")).run(timeout=20)
                self.assert_sin_excepciones(app)
                self.assertEqual(len(app.get("download_button")), 2)
                self.assertEqual(len(app.get("plotly_chart")), 3)
