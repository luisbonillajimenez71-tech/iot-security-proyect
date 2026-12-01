"""Regresiones de la auditoría final; únicamente fixtures, mocks y SQLite temporal."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from core.parser import read_log
from evaluation.store import Store
from evaluation import service

ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
SDK = bool(importlib.util.find_spec("google") and importlib.util.find_spec("google.genai"))


class QualityContractsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"LAB_DIR": str(self.root)})
        env.start(); self.addCleanup(env.stop)
        self.store = Store(self.root / "evaluations")

    def test_plan_guardado_se_puede_validar_de_nuevo(self):
        s = self.store.create("Fixture", "sintetica")
        s = service.guardar_plan(self.store, s["id"], {"casos": [{"escenario": "SIM-01"}]})
        nuevo = service.guardar_plan(self.store, s["id"], s["plan"])
        self.assertEqual(nuevo["plan"]["casos"], s["plan"]["casos"])

    def test_procedencia_de_inventario_no_cambia_al_vincular_live(self):
        s = self.store.create("Fixture", "campo", "192.168.50.0/24", "192.168.50.10")
        archivos = {n: (ROOT / "data/sample" / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}
        s = service.vincular_logs(self.store, s["id"], archivos, "sintetica")
        ids = list(s["ids"])
        s = service.vincular_live(self.store, s["id"])
        self.assertEqual(s.get("inventario_procedencia"), "sintetica")
        self.assertEqual(s.get("inventario_fuentes"), ids)

    def test_logs_rechazan_coleccion_no_objeto(self):
        s = self.store.create("Fixture", "sintetica")
        with self.assertRaises(ValueError):
            service.vincular_logs(self.store, s["id"], ["eve.json"], "sintetica")

    def test_exportar_entorno_exige_nombre_explicito(self):
        self.store.create("A", "sintetica")
        self.store.create("B", "sintetica")
        for valor in (None, "", [], 42):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                self.store.bundle_environment(valor)

    def test_json_objeto_multilinea(self):
        ruta = self.root / "evento.json"
        ruta.write_text(json.dumps({"event_type": "flow", "proto": "TCP"}, indent=2), encoding="utf-8")
        records, errors = read_log(ruta)
        self.assertEqual(len(records), 1)
        self.assertEqual(errors, [])

    def test_lector_ids_omite_tipos_incorrectos_y_conserva_alerta_valida(self):
        from simulator.alertas_vivo import leer_alertas
        ruta = self.root / "eve.json"
        records = [[], None, {"event_type": "alert", "alert": []},
                   {"event_type": "alert", "alert": {"signature": "Fixture", "severity": 2}}]
        ruta.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
        with patch("simulator.alertas_vivo.REGISTRO_IDS", ruta):
            alerts = leer_alertas()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["firma"], "Fixture")

    @unittest.skipUnless(SDK, "SDK opcional no instalado")
    def test_planificadores_no_revelan_error_del_proveedor_y_cierran_cliente(self):
        from simulator.generador_ia import generar_plan
        from simulator.planificador_campo import generar_plan_campo
        for func, args in ((generar_plan, (2,)), (generar_plan_campo, (["CAM-01"],))):
            with self.subTest(func=func.__name__), patch("configuracion.credenciales", return_value=("FAKE_KEY", "modelo-fixture")), patch("google.genai.Client") as client:
                client.return_value.models.generate_content.side_effect = RuntimeError("FAKE_SECRET del proveedor")
                with self.assertRaises(ValueError) as caught:
                    func(*args)
                self.assertNotIn("FAKE_SECRET", str(caught.exception))
                client.return_value.close.assert_called_once()

    @unittest.skipUnless(UI, "Dependencias UI no instaladas")
    def test_bd_corrupta_se_informa_sin_romper_pagina(self):
        from streamlit.testing.v1 import AppTest
        # Solo se corrompe el almacén temporal creado por la prueba.
        self.store.db.write_bytes(b"fixture no sqlite")
        app = AppTest.from_file(str(ROOT / "dashboard/sessions.py")).run(timeout=20)
        self.assertEqual([x.message for x in app.exception], [])
        self.assertTrue(app.error)

    @unittest.skipUnless(UI, "Dependencias UI no instaladas")
    def test_error_sqlite_operacion_se_presenta_sin_traza(self):
        from dashboard.workspace import accion
        with patch("dashboard.workspace.st") as st:
            def fallo():
                raise sqlite3.OperationalError("fixture bloqueado")
            self.assertIsNone(accion(fallo))
            st.error.assert_called_once()

    @unittest.skipUnless(SDK, "SDK opcional no instalado")
    def test_planes_validos_con_proveedor_simulado(self):
        from simulator.generador_ia import generar_plan
        from simulator.planificador_campo import generar_plan_campo
        cases = [(generar_plan, (2,), {"casos": [{"escenario": "SIM-01"}, {"escenario": "SIM-02"}]}),
                 (generar_plan_campo, (["CAM-01"],), {"casos": ["CAM-01"]})]
        for func, args, raw in cases:
            with self.subTest(func=func.__name__), patch("configuracion.credenciales", return_value=("FAKE_KEY", "modelo-fixture")), patch("google.genai.Client") as client:
                client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(raw))
                plan = func(*args)
                self.assertEqual(len(plan["casos"]), len(raw["casos"]))
                client.return_value.close.assert_called_once()

    @unittest.skipUnless(SDK, "SDK opcional no instalado")
    def test_errores_ia_sin_clave_denegacion_modelo_cuota_timeout(self):
        from analizador_ia import analizar_evento
        class ProviderError(RuntimeError):
            def __init__(self, code):
                super().__init__("FAKE_SECRET en error del proveedor")
                self.code = code
        for error in [ProviderError(n) for n in (401, 403, 404, 429)] + [TimeoutError("FAKE_SECRET")]:
            with self.subTest(tipo=type(error).__name__, code=getattr(error, "code", None)), patch("configuracion.credenciales", return_value=("FAKE_KEY", "modelo-fixture")), patch("google.genai.Client") as client:
                client.return_value.models.generate_content.side_effect = error
                response = analizar_evento({"cantidad_de_eventos": 1})
                self.assertTrue(response.startswith("Error"))
                self.assertNotIn("FAKE_SECRET", response)
                client.return_value.close.assert_called_once()
        with patch("configuracion.credenciales", side_effect=ValueError("FAKE_SECRET")), patch("google.genai.Client") as client:
            self.assertTrue(analizar_evento({}).startswith("Error"))
            client.assert_not_called()

    @unittest.skipUnless(UI, "Dependencias UI no instaladas")
    def test_navegacion_completa_preserva_sesion_sin_sensores(self):
        from streamlit.testing.v1 import AppTest
        s = self.store.create("Fixture", "sintetica")
        with patch("simulator.monitor_vivo.REGISTRO", self.root / "ausente-trafico"), \
             patch("simulator.alertas_vivo.REGISTRO_IDS", self.root / "ausente-ids"), \
             patch("simulator.monitor_vivo.leer_trafico", return_value=[]):
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
            for page in ("sessions.py", "session_inventory.py", "security_tests.py", "evidence.py", "settings.py", "pages/4_Monitor_en_vivo.py", "overview.py"):
                with self.subTest(page=page):
                    app.switch_page(page).run(timeout=20)
                    self.assertEqual([e.message for e in app.exception], [])
                    self.assertEqual([e.value for e in app.error], [])
            self.assertEqual(app.session_state["sesion_activa"], s["id"])
