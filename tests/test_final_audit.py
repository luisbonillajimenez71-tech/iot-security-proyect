"""Regresiones finales: fallos de IO, estados de procesos y sesiones anteriores."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sensor.controller import CaptureController
from tests.test_capture import policy, params, INTERFACES

UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
ROOT = Path(__file__).resolve().parents[1]


class FinalCaptureAuditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.processes = []
        self.now = 0
        self.released = 0
        def spawn(cmd, **kwargs):
            process = SimpleNamespace(pid=8000 + len(self.processes), code=None)
            process.poll = lambda: process.code
            handle = kwargs["stderr"] if "tcpdump" in cmd[0] else kwargs["stdout"]
            handle.write(b"listening on eth0\nengine started\n"); handle.flush()
            self.processes.append(process)
            return process
        def stop(process, sig):
            process.code = 0
        def release():
            self.released += 1
        self.c = CaptureController(policy(), self.base, lambda: INTERFACES, popen=spawn,
                                   clock=lambda: self.now, send_signal=stop, release=release)
        self.r = self.c.start({**params(), "duration": 60})
        self.c.tick()
        self.addCleanup(self.close)

    def close(self):
        self.c.stop(self.r["session_id"], self.r["capture_id"])
        self.c.tick()

    def test_rotacion_de_colas_no_pierde_inicio_confirmado(self):
        p = self.base / self.r["capture_id"]
        (p / "tcpdump.stderr").write_bytes(b"x" * 70000)
        (p / "suricata-console.log").write_bytes(b"x" * 70000)
        self.now = 21
        self.c.tick()
        self.assertEqual(self.c.status()["state"], "activo")

    def test_no_declara_activo_tras_morir_un_proceso_antes_del_tick(self):
        self.processes[0].code = 1
        self.assertNotEqual(self.c.status()["state"], "activo")
        self.c.tick(); self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")

    def test_fallo_de_manifest_no_declara_finalizacion_correcta(self):
        original = Path.write_text
        def fail(path, *args, **kwargs):
            if path.name == "manifest.json":
                raise PermissionError("fixture: sin permisos")
            return original(path, *args, **kwargs)
        with patch("pathlib.Path.write_text", new=fail):
            self.c.stop(self.r["session_id"], self.r["capture_id"])
            self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")
        self.assertIn("manifiesto", self.c.status()["error"])
        self.assertEqual(self.released, 1)
        self.assertEqual(json.loads((self.base / self.r["capture_id"] / "status.json").read_text())["state"], "error")

    def test_error_lectura_no_impide_consultar_procesos_ni_detener(self):
        with patch("pathlib.Path.open", side_effect=PermissionError("fixture")):
            estado = self.c.status()
        self.assertTrue(all(p["running"] for p in estado["processes"].values()))
        self.assertTrue(all(v is None for v in estado["counters"].values()))
        self.close()
        self.assertFalse(any(p["running"] for p in self.c.status()["processes"].values()))


class FinalPrivacyAuditTest(unittest.TestCase):
    def test_campo_con_ids_sintetico_no_lo_presenta_como_alertas_reales(self):
        from evaluation.store import Store
        from evaluation import service
        from evaluation.privacy import resumen_sesion
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            s = store.create("Fixture", "campo", "192.168.50.0/24", "192.168.50.10")
            service.vincular_logs(store, s["id"], {n: (ROOT / "data/demo" / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}, "sintetica")
            service.configurar_alcance(store, s["id"], ["192.168.50.11"], ["CAM-02"])
            s = service.guardar_plan(store, s["id"], {"casos": [{"id": "CAM-02"}]})
            with patch("simulator.campo.verificar_http", return_value={"respuesta": True}):
                s = service.ejecutar(store, s["id"], confirmado=True, autorizacion=service.huella(s))
            contexto = resumen_sesion(s)["contexto"]
            self.assertEqual(contexto["tipo_datos"], "resultados_campo")
            self.assertEqual(contexto["registros"], "sinteticos")
            self.assertEqual(contexto["alertas_ids"], "sinteticas")
            self.assertEqual(contexto["vulnerabilidades_confirmadas"], 0)


@unittest.skipUnless(UI, "Dependencias de interfaz opcionales")
class FinalPagesAuditTest(unittest.TestCase):
    def test_las_siete_paginas_y_sesion_anterior_sin_campos_de_captura(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.store import Store
        from evaluation.demo import crear_demostracion
        from evaluation import service
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LAB_DIR": tmp}):
            store = Store()
            s = crear_demostracion(store)
            # Esquema anterior: sin campos opcionales incorporados por el controlador.
            self.assertNotIn("capturas", s)
            baseline = store.get(s["id"])
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            app.session_state["sesion_activa"] = s["id"]
            app.session_state["dashboard_source"] = "Sesión de evaluación"
            app.run()
            for page in ("overview.py", "pages/4_Monitor_en_vivo.py", "session_inventory.py", "sessions.py", "security_tests.py", "evidence.py", "settings.py"):
                with self.subTest(page=page):
                    app.switch_page(page).run()
                    self.assertFalse(app.exception)
                    self.assertFalse(app.error)
                    self.assertEqual(app.session_state["sesion_activa"], s["id"])
            self.assertEqual(store.get(s["id"]), baseline)
            self.assertEqual(service.metricas(baseline)["clasificacion_sintetica"]["VP"], 8)
            self.assertTrue(store.bundle(s["id"]))

    def test_control_sigue_sesion_activa_al_volver_de_otro_modulo(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.store import Store
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LAB_DIR": tmp}):
            store = Store()
            a = store.create("A", "campo", "10.44.0.0/24", "10.44.0.9")
            b = store.create("B", "campo", "10.44.0.0/24", "10.44.0.9")
            def responder(op, data=None):
                state = {"state": "detenido", "capture_id": None, "processes": {}}
                return {"interfaces": [{**INTERFACES[0], "networks": ["10.44.0.0/24"]}], "max_duration": 60, "status": state} if op == "info" else state
            with patch("sensor.client.request", side_effect=responder):
                app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
                app.session_state["sesion_activa"] = a["id"]
                app.switch_page("pages/4_Monitor_en_vivo.py").run()
                self.assertEqual(app.session_state["captura_sesion"], a["id"])
                app.switch_page("sessions.py").run()
                next(x for x in app.selectbox if x.label == "Sesión de evaluación").set_value(b["id"]).run()
                app.switch_page("pages/4_Monitor_en_vivo.py").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["captura_sesion"], b["id"])


if __name__ == "__main__":
    unittest.main()
