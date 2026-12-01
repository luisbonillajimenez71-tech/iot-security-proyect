"""Recorridos de la interfaz integrada sobre almacenes temporales."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation.store import Store
from evaluation import service

ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


@unittest.skipUnless(UI, "Requiere dependencias de interfaz")
class WorkspaceFlowTest(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"LAB_DIR": str(self.root)})
        env.start(); self.addCleanup(env.stop)
        export = patch("dashboard.pruebas_locales.listar_pruebas", return_value=[])
        export.start(); self.addCleanup(export.stop)
        self.store = Store(self.root / "evaluations")

    def page(self, name):
        return self.AppTest.from_file(str(ROOT / "dashboard" / name)).run(timeout=20)

    def clean(self, app):
        self.assertEqual([x.message for x in app.exception], [])
        self.assertEqual([x.value for x in app.error], [])

    def test_crear_sesion_desde_formulario(self):
        app = self.page("sessions.py")
        next(x for x in app.button if x.label == "Crear sesión").click().run()
        self.clean(app)
        self.assertEqual(len(self.store.list()), 1)
        self.assertEqual(self.store.list()[0]["modalidad"], "sintetica")

    def test_sesiones_vacias_y_configuracion_no_exigen_sensores(self):
        for name in ("sessions.py", "security_tests.py", "session_inventory.py", "evidence.py", "settings.py"):
            with self.subTest(name=name):
                app = self.page(name)
                self.clean(app)

    def test_simulacion_persistida_dashboard_y_paquete(self):
        s = self.store.create("Laboratorio", "sintetica")
        service.guardar_plan(self.store, s["id"], {"casos": [{"escenario": "SIM-01"}, {"escenario": "SIM-02"}]})
        app = self.page("app.py")
        app.switch_page("security_tests.py").run()
        self.clean(app)
        next(x for x in app.button if x.label == "Ejecutar plan de la sesión").click().run()
        self.clean(app)
        self.assertEqual(self.store.get(s["id"])["estado"], "completada")
        self.assertEqual(len(app.get("download_button")), 2)
        app.switch_page("overview.py").run()
        app.radio[0].set_value("Sesión de evaluación").run()
        self.clean(app)
        self.assertTrue(app.dataframe)
        app.switch_page("evidence.py").run()
        next(x for x in app.button if x.label == "Preparar paquete ZIP con SHA-256").click().run()
        self.clean(app)
        etiquetas = {x.proto.label for x in app.get("download_button")}
        self.assertTrue({"Descargar paquete de la sesión", "Descargar métricas CSV"}.issubset(etiquetas))

    def test_inventario_a_alcance_sin_ejecutar_dispositivos(self):
        s = self.store.create("Laboratorio", "campo", "192.168.50.0/24", "192.168.50.10")
        app = self.page("session_inventory.py")
        next(x for x in app.button if x.label == "Cargar muestras sintéticas en esta sesión").click().run()
        self.clean(app)
        self.assertTrue(self.store.get(s["id"])["inventario"])
        app = self.page("security_tests.py")
        next(x for x in app.multiselect if x.label == "Verificaciones permitidas").set_value(["CAM-02"]).run()
        permiso = next(x for x in app.checkbox if x.label.startswith("Autorizo expresamente"))
        permiso.check().run()
        next(x for x in app.button if x.label == "Guardar alcance autorizado y plan manual").click().run()
        self.clean(app)
        s = self.store.get(s["id"])
        self.assertEqual(len(s["alcance"]["destinos"]), 1)
        self.assertFalse(s["runs"])
        ejecutar = next(x for x in app.button if x.label == "Ejecutar plan de la sesión")
        self.assertTrue(ejecutar.disabled)
        next(x for x in app.radio if x.label == "Modalidad de selección").set_value("Todos los autorizados del inventario").run()
        self.clean(app)

    def test_campo_mock_y_resultado_sin_reimportar(self):
        s = self.store.create("Laboratorio", "campo", "192.168.1.0/24", "192.168.1.8")
        service.configurar_alcance(self.store, s["id"], ["192.168.1.6"], ["CAM-02"])
        service.guardar_plan(self.store, s["id"], {"casos": [{"id": "CAM-02"}]})
        with patch("simulator.campo.verificar_http", return_value={"respuesta": True}) as comprobar:
            app = self.page("security_tests.py")
            next(x for x in app.checkbox if x.label.startswith("Confirmo la ejecución real")).check().run()
            next(x for x in app.button if x.label == "Ejecutar plan de la sesión").click().run()
            self.clean(app)
            comprobar.assert_called_once_with("192.168.1.6", "192.168.1.0/24", 80)
        self.assertEqual(self.store.get(s["id"])["runs"][-1]["correlacion"]["estado"], "sin_fuente")
