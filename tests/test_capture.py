"""Servicio y web integrados con transporte simulado: nunca se inicia un sensor real."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import stat
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid

from sensor.controller import CaptureController, contadores, salida_esperada
from sensor.daemon import CaptureAPI
from sensor.policy import validar_inicio, validar_politica
from sensor import client

ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


def policy():
    return {"operator_uid": 1000, "interfaces": {"eth0": {"addresses": ["10.44.0.9"], "networks": ["10.44.0.0/24"]}},
            "max_duration": 60, "max_capture_bytes": 1048576}


def params():
    return {"session_id": str(uuid.uuid4()), "request_id": str(uuid.uuid4()), "interface": "eth0",
            "source_ip": "10.44.0.9", "scope": "10.44.0.0/24", "duration": 30, "confirmed": True, "promiscuous": False}


INTERFACES = [{"name": "eth0", "up": True, "addresses": ["10.44.0.9"], "promiscuous": False}]


class CaptureTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.now = 0
        self.spawned, self.signals = [], []
        self.auto_exit = True
        self.ready = True
        self.acquire, self.release = Mock(), Mock()
        self.c = CaptureController(policy(), self.base, lambda: INTERFACES, popen=self.spawn,
                                   clock=lambda: self.now, send_signal=self.send,
                                   acquire=self.acquire, release=self.release)

    def spawn(self, cmd, **kwargs):
        p = SimpleNamespace(pid=9000 + len(self.spawned), code=None, cmd=cmd, kwargs=kwargs)
        p.poll = lambda: p.code
        if self.ready:
            if "tcpdump" in cmd[0]:
                kwargs["stderr"].write(b"listening on eth0, link-type EN10MB\n")
                kwargs["stderr"].flush()
            else:
                kwargs["stdout"].write(b"all packet processing threads initialized, engine started.\n")
                kwargs["stdout"].flush()
        self.spawned.append(p)
        return p

    def send(self, p, sig):
        self.signals.append((p.pid, sig))
        if self.auto_exit and sig in (signal.SIGINT, signal.SIGTERM, getattr(signal, "SIGKILL", 9)):
            p.code = 0

    def start(self):
        self.request = params()
        self.result = self.c.start(self.request)
        self.addCleanup(self.close)
        return self.result

    def close(self):
        for p in self.spawned:
            p.code = 0
        if self.c.current and self.c.current["state"] in {"iniciando", "activo", "deteniendo"}:
            self.c.stop(self.c.current["session_id"], self.c.current["capture_id"])
            self.c.tick()

    def test_parametros_cerrados_y_sin_promiscuidad(self):
        for cambio in ({"duration": 601}, {"duration": True}, {"confirmed": False}, {"promiscuous": True},
                       {"interface": "eth0; id"}, {"interface": "any"}, {"source_ip": "10.44.0.8"},
                       {"scope": "0.0.0.0/0"}, {"scope": "10.45.0.0/24"}, {"scope": "host 10.44.0.9;id"},
                       {"session_id": "../../etc"}, {"command": "id"}):
            with self.subTest(cambio=cambio), self.assertRaises((ValueError, TypeError)):
                validar_inicio(policy(), {**params(), **cambio}, INTERFACES)
        for actuales in ([], [{**INTERFACES[0], "up": False}], [{**INTERFACES[0], "promiscuous": True}]):
            with self.assertRaises(ValueError):
                validar_inicio(policy(), params(), actuales)

    def test_politica_sin_autorizaciones_o_uid_root_rechazada(self):
        for cambio in ({"operator_uid": 0}, {"max_duration": 601}, {"interfaces": {}}, {"shell": "bash"}):
            with self.assertRaises(ValueError):
                validar_politica({**policy(), **cambio})

    def test_activo_requiere_dos_procesos_y_confirmacion_de_inicio(self):
        self.ready = False
        r = self.start()
        p = self.base / r["capture_id"]
        (p / "trafico.log").write_text("archivo presente", encoding="utf-8")
        self.c.tick()
        self.assertEqual(self.c.status()["state"], "iniciando")
        self.now = 21
        self.c.tick(); self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")

    def test_argumentos_fijos_bpf_y_conservacion_de_archivos(self):
        r = self.start()
        self.c.tick()
        self.assertEqual(self.c.status()["state"], "activo")
        self.assertIn("-p", self.spawned[0].cmd)
        self.assertIn("ip and net 10.44.0.0/24", self.spawned[0].cmd)
        for p in self.spawned:
            self.assertFalse(p.kwargs["shell"])
            self.assertTrue(p.kwargs["start_new_session"])
        self.assertIn("promisc: no", (self.base / r["capture_id"] / "pcap.yaml").read_text())
        self.c.stop(r["session_id"], r["capture_id"]); self.c.tick()
        self.assertEqual(self.c.status()["state"], "detenido")
        folder = self.base / r["capture_id"]
        manifest = json.loads((folder / "manifest.json").read_text())
        for name, digest in manifest.items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        self.release.assert_called_once()

    def test_timeout_propio_finaliza_y_no_confunde_codigo_124_temprano(self):
        self.start(); self.c.tick()
        self.now = 30
        self.c.tick(); self.c.tick()
        self.assertEqual(self.c.status()["state"], "finalizado")
        self.assertEqual(self.c.status()["remaining_seconds"], 0)
        self.assertTrue(salida_esperada(124, "duracion"))
        self.assertFalse(salida_esperada(124, "operador"))

    def test_fallo_sensor_detiene_el_otro_y_codigo_queda_visible(self):
        self.start()
        self.spawned[1].code = 124
        self.c.tick(); self.c.tick()
        s = self.c.status()
        self.assertEqual(s["state"], "error")
        self.assertEqual(s["processes"]["suricata"]["exit_code"], 124)
        self.assertFalse(s["processes"]["tcpdump"]["running"])

    def test_arranque_parcial_fallido_no_deja_proceso_huerfano(self):
        original = self.c.popen
        self.c.popen = lambda *a, **k: original(*a, **k) if not self.spawned else (_ for _ in ()).throw(OSError("fixture"))
        self.start(); self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")
        self.assertFalse(self.c.status()["processes"]["tcpdump"]["running"])

    def test_no_duplicados_idempotencia_y_bloqueo_entre_sesiones(self):
        r = self.start()
        self.assertEqual(self.c.start(self.request)["capture_id"], r["capture_id"])
        self.assertEqual(len(self.spawned), 2)
        with self.assertRaises(ValueError):
            self.c.start(params())
        with self.assertRaises(ValueError):
            self.c.stop(str(uuid.uuid4()), r["capture_id"])
        with self.assertRaises(ValueError):
            self.c.start({**self.request, "duration": 20})

    def test_carrera_de_inicio_solo_inicia_un_par(self):
        api = CaptureAPI(self.c)
        def attempt(_):
            try:
                return api.handle(1000, {"op": "start", "params": params()})["capture_id"]
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            resultados = list(pool.map(attempt, range(4)))
        self.addCleanup(self.close)
        self.assertEqual(sum(x is not None for x in resultados), 1)
        self.assertEqual(len(self.spawned), 2)

    def test_detencion_forzada_acotada_no_libera_hasta_terminar(self):
        r = self.start()
        self.auto_exit = False
        self.c.stop(r["session_id"], r["capture_id"])
        self.now = 5; self.c.tick()
        self.now = 7; self.c.tick()
        self.assertTrue(any(sig == getattr(signal, "SIGKILL", 9) for _, sig in self.signals))
        self.release.assert_not_called()
        for p in self.spawned:
            p.code = -9
        self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")
        self.release.assert_called_once()

    def test_presupuesto_de_registros_detiene_sin_borrar(self):
        r = self.start()
        path = self.base / r["capture_id"] / "trafico.log"
        path.write_bytes(b"x" * 1048577)
        self.c.tick(); self.c.tick()
        self.assertEqual(self.c.status()["state"], "error")
        self.assertEqual(path.stat().st_size, 1048577)

    def test_contadores_ausentes_son_nd_y_origenes_separados(self):
        r = self.start()
        path = self.base / r["capture_id"]
        self.assertTrue(all(v is None for v in contadores(path).values()))
        with (path / "tcpdump.stderr").open("ab") as f:
            f.write(b"12 packets captured\n3 packets dropped by kernel\n")
        (path / "suricata" / "eve.json").write_text(json.dumps({"event_type": "stats", "stats": {"decoder": {"pkts": 9}}}) + "\n")
        self.assertEqual(contadores(path), {"capturados_tcpdump": 12, "descartados_kernel_tcpdump": 3, "decodificados_suricata": 9})

    def test_api_uid_y_operaciones_no_autorizadas(self):
        api = CaptureAPI(self.c)
        with self.assertRaises(PermissionError):
            api.handle(1001, {"op": "start", "params": params()})
        for message in ({"op": "exec", "params": {}}, {"op": "status", "params": {"path": "/etc/passwd"}}, {"op": "status", "params": {}, "extra": 1}):
            with self.assertRaises(ValueError):
                api.handle(1000, message)
        self.assertEqual(self.spawned, [])

    def test_cliente_y_api_integrados_con_ipc_simulado(self):
        api = CaptureAPI(self.c)
        class SocketFixture:
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def settimeout(self, value): self.timeout = value
            def connect(self, path): pass
            def getsockopt(self, *_): return struct.pack("3i", 99, 2000, 2000)
            def sendall(self, data):
                self.response = json.dumps({"ok": True, "data": api.handle(1000, json.loads(data))}).encode() + b"\n"
            def makefile(self, *_): return io.BytesIO(self.response)
        meta = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o660, st_uid=2000)
        with patch("sensor.client.platform.system", return_value="Linux"), \
             patch("sensor.client.os.geteuid", return_value=1000, create=True), \
             patch("sensor.client.os.getuid", return_value=1000, create=True), \
             patch("sensor.client.SOCKET") as path, \
             patch("sensor.client.socket.AF_UNIX", 1, create=True), \
             patch("sensor.client.socket.SO_PEERCRED", 17, create=True), \
             patch("sensor.client.socket.socket", return_value=SocketFixture()):
            path.lstat.return_value = meta
            path.parent.lstat.return_value = SimpleNamespace(st_mode=stat.S_IFDIR | 0o750, st_uid=2000)
            self.assertEqual(client.request("info")["interfaces"][0]["name"], "eth0")
            r = client.request("start", params())
            self.addCleanup(self.close)
            self.c.tick()
            self.assertEqual(client.request("status")["state"], "activo")
            client.request("stop", {"session_id": r["session_id"], "capture_id": r["capture_id"]})
            self.c.tick()
            self.assertEqual(client.request("status")["state"], "detenido")

    def test_windows_no_abre_socket_y_paths_arbitrarios_rechazados(self):
        with patch("sensor.client.platform.system", return_value="Windows"), patch("sensor.client.socket.socket") as crear:
            with self.assertRaises(client.SensorUnavailable):
                client.request("info")
            crear.assert_not_called()
        with self.assertRaises(ValueError):
            client.archivo_captura("../../etc", "status.json")
        with self.assertRaises(ValueError):
            client.archivo_captura(str(uuid.uuid4()), "../../etc/passwd")

    def test_respuesta_perdida_persiste_solicitud_y_se_resuelve_sin_reiniciar(self):
        from evaluation.store import Store
        from evaluation.service import editable
        store = Store(self.base / "sessions")
        s = store.create("Fixture", "campo", "10.44.0.0/24", "10.44.0.9")
        req = params(); req["session_id"] = s["id"]
        def perdida(op, data=None):
            if op == "start":
                self.c.start(data)
                self.addCleanup(self.close)
                raise client.SensorUnavailable("Respuesta perdida, fixture")
            return self.c.status()
        with patch("sensor.client.request", side_effect=perdida) as pedir:
            self.assertIsNone(client.iniciar_sesion(store, s["id"], req))
            with self.assertRaises(ValueError):
                editable(store.get(s["id"]))
            recuperada = client.resolver_inicio(store, s["id"])
        self.assertNotIn("captura_inicio_pendiente", recuperada)
        self.assertEqual(recuperada["captura_controlada"], self.c.status()["capture_id"])
        self.assertEqual([c.args[0] for c in pedir.call_args_list], ["start", "status"])
        self.assertEqual(len(self.spawned), 2)

    def test_no_cambia_fuente_durante_evaluacion_o_fuera_de_alcance(self):
        from evaluation.store import Store
        store = Store(self.base / "sessions")
        s = store.create("Fixture", "campo", "10.44.0.0/24", "10.44.0.9")
        req = params(); req["session_id"] = s["id"]
        with patch("sensor.client.request") as pedir:
            with self.assertRaises(ValueError):
                client.iniciar_sesion(store, s["id"], {**req, "scope": "10.44.0.0/16"})
            store.mutate(s["id"], lambda d: d.update(estado="ejecutando"))
            with self.assertRaises(ValueError):
                client.iniciar_sesion(store, s["id"], req)
            pedir.assert_not_called()

    def test_socket_inseguro_o_ausente_nunca_se_interpreta_como_activo(self):
        with patch("sensor.client.platform.system", return_value="Linux"), \
             patch("sensor.client.socket.AF_UNIX", 1, create=True), \
             patch("sensor.client.os.geteuid", return_value=1000, create=True), \
             patch("sensor.client.os.getuid", return_value=1000, create=True), \
             patch("sensor.client.SOCKET") as path, patch("sensor.client.socket.socket") as crear:
            for mode, uid in ((stat.S_IFSOCK | 0o666, 2000), (stat.S_IFSOCK | 0o660, 1000)):
                path.lstat.return_value = SimpleNamespace(st_mode=mode, st_uid=uid)
                with self.assertRaises(client.SensorUnavailable):
                    client.request("status")
            path.lstat.return_value = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o660, st_uid=2000)
            path.parent.lstat.return_value = SimpleNamespace(st_mode=stat.S_IFDIR | 0o777, st_uid=2000)
            with self.assertRaises(client.SensorUnavailable):
                client.request("status")
            path.lstat.side_effect = FileNotFoundError("fixture")
            with self.assertRaises(client.SensorUnavailable):
                client.request("status")
            crear.assert_not_called()

    def test_copia_final_verificada_y_snapshot_ids_sin_modificar_original(self):
        from evaluation.store import Store
        from evaluation import service
        store = Store(self.base / "sessions")
        s = store.create("Fixture", "campo", "10.44.0.0/24", "10.44.0.9")
        req = params(); req["session_id"] = s["id"]
        r = self.c.start(req)
        self.addCleanup(self.close)
        p = self.base / r["capture_id"] / "suricata" / "eve.json"
        data = json.dumps({"timestamp": "2026-12-02T10:00:00Z", "event_type": "flow", "src_ip": "10.44.0.9", "dest_ip": "10.44.0.10", "proto": "TCP"}).encode() + b"\n"
        p.write_bytes(data)
        store.mutate(s["id"], lambda d: d.update(capturas=[r], captura_controlada=r["capture_id"]))
        with patch("sensor.client.BASE", self.base):
            aid = service._snapshot_live(store, s["id"])
            self.assertEqual(store.read(s["id"], aid), data)
            self.c.stop(s["id"], r["capture_id"]); self.c.tick()
            final = self.c.status()
            copied = client.importar_finalizada(store, s["id"], final)
            self.assertEqual(copied["procedencia"], "real")
            self.assertTrue(copied["inventario"])
            self.assertEqual(p.read_bytes(), data)
            p.write_bytes(data + b"{}")
            with self.assertRaises(ValueError):
                client.importar_finalizada(store, s["id"], final)


@unittest.skipUnless(UI, "Requiere dependencias de interfaz")
class CaptureUITest(unittest.TestCase):
    def test_serie_por_segundo_cuenta_paquetes_sin_rellenar_huecos(self):
        from dashboard.ui import serie_temporal
        datos = [{"timestamp": t} for t in ("2026-12-02T10:00:00Z", "2026-12-02T10:00:00.1Z", "2026-12-02T10:00:03Z")]
        serie = serie_temporal(datos, frecuencia="1s")
        self.assertEqual(serie["Eventos"].tolist(), [2, 1])

    def test_formulario_iniciar_detener_sin_sensor_real(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.store import Store
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, {"LAB_DIR": tmp.name}):
            s = Store().create("Fixture", "campo", "10.44.0.0/24", "10.44.0.9")
            estado = {"state": "detenido", "capture_id": None, "processes": {}}
            def responder(op, data=None):
                if op == "info":
                    return {"interfaces": [{**INTERFACES[0], "networks": ["10.44.0.0/24"]}], "max_duration": 60, "status": dict(estado)}
                if op == "start":
                    estado.update(**data, state="iniciando", capture_id=str(uuid.uuid4()), started_utc="2026-12-02T10:00:00Z", updated_utc="2026-12-02T10:00:00Z", elapsed_seconds=0, remaining_seconds=30)
                if op == "stop":
                    estado["state"] = "deteniendo"
                return dict(estado)
            with patch("sensor.client.request", side_effect=responder) as pedir:
                app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
                app.session_state["sesion_activa"] = s["id"]
                app.switch_page("pages/4_Monitor_en_vivo.py").run()
                self.assertFalse(app.exception)
                self.assertTrue(next(b for b in app.button if b.label == "Iniciar monitoreo").disabled)
                next(c for c in app.checkbox if c.label.startswith("Autorizo expresamente esta captura")).check().run()
                next(b for b in app.button if b.label == "Iniciar monitoreo").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any(call.args[0] == "start" for call in pedir.call_args_list))
                self.assertIn("captura_controlada", Store().get(s["id"]))
                self.assertTrue(any("Captura controlada · en transición" in m.value for m in app.markdown))
                next(t for t in app.text_input if t.label == "Filtrar por IP de origen o destino").set_value("10.44.").run()
                pedir.reset_mock()
                next(b for b in app.button if b.label == "Limpiar filtros").click().run()
                self.assertFalse(any(c.args[0] in ("start", "stop") for c in pedir.call_args_list))
                self.assertEqual(next(t.value for t in app.text_input if t.label == "Filtrar por IP de origen o destino"), "")
                self.assertEqual(estado["state"], "iniciando")
                estado["state"] = "activo"
                app.run()
                self.assertTrue(any("Captura activa verificada" in m.value for m in app.markdown))
                next(t for t in app.text_input if t.label == "Filtrar por IP de origen o destino").set_value("10.44.").run()
                next(b for b in app.button if b.label == "Detener monitoreo").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(estado["state"], "deteniendo")
                self.assertEqual(next(t for t in app.text_input if t.label == "Filtrar por IP de origen o destino").value, "10.44.")
                with patch("platform.system", return_value="Linux"):
                    app.switch_page("sessions.py").run()
                    self.assertFalse(app.exception)
                    self.assertEqual(app.session_state["sesion_activa"], s["id"])
                    self.assertTrue(any("Captura: deteniendo" in c.value for c in app.caption))


if __name__ == "__main__":
    unittest.main()
