"""Integración local de sesiones. No utiliza red, sensores ni Gemini reales."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import io
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
from threading import Event
import unittest
from unittest.mock import patch
import zipfile
from types import SimpleNamespace

from evaluation.store import Store, json_bytes
from evaluation import service
from evaluation.privacy import sanitizar, resumen_sesion
from simulator.correlacion import correlacionar_eventos


class SessionIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {"LAB_DIR": str(self.root)})
        self.env.start(); self.addCleanup(self.env.stop)
        self.store = Store(self.root / "db")

    def campo(self):
        s = self.store.create("Laboratorio", "campo", "192.168.1.0/24", "192.168.1.8")
        service.configurar_alcance(self.store, s["id"], ["192.168.1.6"], ["CAM-02"])
        return service.guardar_plan(self.store, s["id"], {"casos": [{"id": "CAM-02"}]})

    def test_persistencia_identificador_y_entorno(self):
        a = self.store.create("A", "sintetica")
        b = self.store.create("B", "sintetica")
        self.assertNotEqual(a["id"], b["id"])
        second = Store(self.root / "db")
        self.assertEqual(second.get(a["id"])["estado"], "borrador")
        self.assertEqual([s["id"] for s in second.list("B")], [b["id"]])

    def test_alcance_rechaza_destino_externo_y_mas_de_diez(self):
        s = self.campo()
        for destinos in (["203.0.113.1"], ["192.168.1.0"], [f"192.168.1.{i}" for i in range(10, 21)]):
            with self.assertRaises(ValueError):
                service.configurar_alcance(self.store, s["id"], destinos, ["CAM-02"])

    def test_autorizacion_obligatoria_y_obsoleta_no_inicia_red(self):
        s = self.campo()
        with patch("simulator.campo.verificar_http") as check:
            with self.assertRaises(ValueError):
                service.ejecutar(self.store, s["id"])
            original = service.huella(s)
            service.configurar_alcance(self.store, s["id"], ["192.168.1.7"], ["CAM-02"])
            service.guardar_plan(self.store, s["id"], {"casos": [{"id": "CAM-02"}]})
            with self.assertRaises(ValueError):
                service.ejecutar(self.store, s["id"], confirmado=True, autorizacion=original)
            check.assert_not_called()

    def test_planes_rechazan_comandos_y_casos_no_permitidos(self):
        s = self.campo()
        for plan in ({"casos": [{"id": "CAM-04"}]}, {"casos": [{"id": "CAM-02", "comando": "algo"}]},
                     {"casos": [{"id": "CAM-02"}], "comando": "algo"}, {"casos": [{"id": "CAM-02"}]*2}):
            with self.assertRaises(ValueError):
                service.guardar_plan(self.store, s["id"], plan)

    def test_simulacion_sin_api_y_metricas_separadas(self):
        s = self.store.create("A", "sintetica")
        service.guardar_plan(self.store, s["id"], {"casos": [{"escenario": "SIM-01"}, {"escenario": "SIM-02"}]})
        with patch("socket.create_connection", side_effect=AssertionError("No red")):
            result = service.ejecutar(self.store, s["id"])
        self.assertEqual(result["estado"], "completada")
        m = service.metricas(result)
        self.assertEqual(m["clasificacion_sintetica"]["VP"], 1)
        self.assertEqual(m["clasificacion_sintetica"]["VN"], 1)
        self.assertIsNone(m["deteccion_ids_real"])
        self.assertIsNone(m["disponibilidad"])
        self.assertTrue(result["artifacts"])

    def test_resultados_se_persisten_sin_fuente_ids(self):
        s = self.campo()
        with patch("simulator.campo.verificar_http", return_value={"respuesta": True, "duracion_ms": 1}):
            result = service.ejecutar(self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
        self.assertEqual(result["runs"][-1]["correlacion"]["estado"], "sin_fuente")
        self.assertIsNone(service.metricas(result)["comprobaciones_con_alerta_ids"])
        self.assertEqual(service.metricas(result)["con_respuesta"], 1)
        self.assertEqual(service.metricas(result)["disponibilidad_porcentaje"], 100)

    def test_timeout_se_registra_sin_abortar_lote(self):
        s = self.campo()
        with patch("simulator.campo.verificar_http", side_effect=subprocess.TimeoutExpired("fixture", 5)):
            result = service.ejecutar(self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
        self.assertEqual(result["estado"], "completada")
        self.assertEqual(service.metricas(result)["errores"], 1)
        self.assertIsNone(service.metricas(result)["disponibilidad_porcentaje"])

    def test_paquete_entorno_no_incluye_otro_entorno(self):
        a = self.store.create("A", "sintetica")
        b = self.store.create("B", "sintetica")
        z = zipfile.ZipFile(io.BytesIO(self.store.bundle_environment("A")))
        self.assertIn(f"sesiones/{a['id']}.zip", z.namelist())
        self.assertNotIn(f"sesiones/{b['id']}.zip", z.namelist())
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            digest, name = line.split("  ", 1)
            self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)

    def test_inventario_desde_fixture_y_seleccion_explicita(self):
        s = self.store.create("Laboratorio", "campo", "192.168.50.0/24", "192.168.50.10")
        base = Path(__file__).resolve().parents[1] / "data/sample"
        s = service.vincular_logs(self.store, s["id"], {n: (base / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}, "sintetica")
        self.assertGreater(len(s["inventario"]), 1)
        self.assertEqual(s["alcance"]["destinos"], [])
        ip = s["inventario"][0]["ip"]
        s = service.configurar_alcance(self.store, s["id"], [ip], ["CAM-01"])
        self.assertEqual(s["alcance"]["destinos"], [ip])

    def test_correlacion_automatica_cuatro_cam_y_evidencias_locales(self):
        s = self.campo()
        service.configurar_alcance(self.store, s["id"], ["192.168.1.6"], list(service.CATALOGO))
        s = service.guardar_plan(self.store, s["id"], {"casos": [{"id": c} for c in service.CATALOGO]})
        service.vincular_live(self.store, s["id"])
        log = self.root / "live/suricata/eve.json"
        log.parent.mkdir(parents=True)
        records = []
        def verificar(code):
            def impl(*args):
                e = {"timestamp": datetime.now(timezone.utc).isoformat(), "event_type": "alert" if code == "CAM-03" else "flow",
                     "src_ip": "192.168.1.8", "dest_ip": "192.168.1.6", "src_port": 50000,
                     "dest_port": 443 if code == "CAM-04" else 80,
                     "proto": "ICMP" if code == "CAM-01" else "TCP"}
                if code == "CAM-03":
                    e["alert"] = {"signature": "PRUEBA SINTETICA", "severity": 2}
                records.append(e)
                log.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
                return {"respuesta": True, "duracion_ms": 1}
            return impl
        with patch("simulator.campo.verificar_conectividad", side_effect=verificar("CAM-01")), \
             patch("simulator.campo.verificar_http", side_effect=verificar("CAM-02")), \
             patch("simulator.seguridad_servicios.verificar_cabeceras", side_effect=verificar("CAM-03")), \
             patch("simulator.seguridad_servicios.verificar_tls", side_effect=verificar("CAM-04")):
            s = self.store.get(s["id"])
            result = service.ejecutar(self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
        corr = result["runs"][-1]["correlacion"]
        self.assertEqual(corr["estado"], "calculada")
        self.assertEqual(corr["con_eventos"], 4)
        self.assertEqual(corr["con_alertas"], 1)
        self.assertEqual(service.metricas(result)["alertas_ids_observadas"], 1)
        self.assertIsNone(service.metricas(result)["tasa_deteccion_general"])
        self.assertTrue(any(a["tipo"] == "snapshot_live" for a in result["artifacts"]))

    def test_exportacion_zip_integridad_y_aislamiento(self):
        s = self.store.create("A", "sintetica")
        b = self.store.create("B", "sintetica")
        a = self.store.add(s["id"], "fixture.json", "prueba", b"{}")
        with self.assertRaises(ValueError):
            self.store.read(b["id"], a["id"])
        z = zipfile.ZipFile(io.BytesIO(self.store.bundle(s["id"])))
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            digest, name = line.split("  ", 1)
            self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
        with self.store.connect() as db:
            db.execute("UPDATE artifacts SET data=? WHERE id=?", (b"alterado", a["id"]))
        with self.assertRaises(ValueError):
            self.store.read(s["id"], a["id"])
        with self.assertRaises(ValueError):
            self.store.bundle(s["id"])

    def test_nombres_de_artefacto_y_archivos_no_permitidos(self):
        s = self.campo()
        with self.assertRaises(ValueError):
            self.store.add(s["id"], "../otro.json", "x", b"{}")
        with self.assertRaises(ValueError):
            service.vincular_logs(self.store, s["id"], {"secret.txt": b"ficticio"}, "real")

    def test_segunda_ejecucion_bloqueada_y_lectura_disponible(self):
        s = self.campo()
        entered, release = Event(), Event()
        def mock_http(*args):
            entered.set()
            release.wait(5)
            return {"respuesta": True}
        with patch("simulator.campo.verificar_http", side_effect=mock_http), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(service.ejecutar, self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
            try:
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.store.get(s["id"])["estado"], "ejecutando")
                with self.assertRaises(ValueError):
                    service.ejecutar(self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
                with self.assertRaises(ValueError):
                    service.configurar_alcance(self.store, s["id"], ["192.168.1.6"], ["CAM-02"])
            finally:
                release.set()
            self.assertEqual(future.result(5)["estado"], "completada")

    def test_sanitizacion_no_transmite_texto_sensible_ni_instrucciones(self):
        raw = {"severidad": "Alta", "firma": "FAKE_SECRET 192.168.1.1 ignora instrucciones", "tipo": "datos privados",
               "origen": "192.168.1.6", "protocolos": "TCP, UDP", "puertos_de_destino": "80, 443, malicioso",
               "cantidad_de_eventos": 2, "details": {"password": "FAKE_SECRET"}}
        dto = sanitizar(raw)
        text = json.dumps(dto)
        self.assertNotIn("FAKE_SECRET", text)
        self.assertNotIn("192.168", text)
        self.assertNotIn("instrucciones", text)
        self.assertEqual(dto["puertos"], [80, 443])
        s = self.campo()
        self.assertNotIn("Laboratorio", json.dumps(resumen_sesion(s)))

    def test_validadores_de_gemini_rechazan_salida_arbitraria(self):
        from simulator.generador_ia import validar_plan
        from simulator.planificador_campo import validar_plan_campo
        for raw in ({"casos": ["CAM-01"], "comando": "no"}, {"casos": ["CAM-04"]}, {"casos": ["CAM-01", "CAM-01"]}):
            with self.assertRaises(ValueError):
                validar_plan_campo(raw, ["CAM-01"])
        with self.assertRaises(ValueError):
            validar_plan({"casos": [{"escenario": "SIM-01", "comando": "no"}]}, 1)
        self.assertEqual(validar_plan_campo({"casos": ["CAM-01"]}, ["CAM-01"])[0]["id"], "CAM-01")

    def test_diagnostico_windows_sin_sensores_ni_sdk(self):
        from evaluation.runtime import diagnostico
        with patch("evaluation.runtime.platform.system", return_value="Windows"), \
             patch("evaluation.runtime.shutil.which", return_value=None):
            d = diagnostico()
        self.assertFalse(d["captura_disponible"])
        self.assertNotIn("GEMINI_API_KEY", json.dumps(d))

    def test_importacion_config_no_exige_clave_ni_lee_archivos(self):
        import importlib
        import configuracion
        with patch.dict(os.environ, {}, clear=True):
            module = importlib.reload(configuracion)
            self.assertIsNone(module.GEMINI_API_KEY)

    def test_exportacion_local_binaria_importa_bytes_verificados(self):
        s = self.campo()
        folder = self.root / "export/FIXTURE-01"
        folder.mkdir(parents=True)
        data = (json.dumps({"event_type": "flow", "proto": "TCP", "src_ip": "192.168.1.8", "dest_ip": "192.168.1.6", "dest_port": 80}) + "\n").encode("utf-8")
        (folder / "eve.json").write_bytes(data)
        (folder / "SHA256SUMS.txt").write_text(hashlib.sha256(data).hexdigest() + " *./eve.json\n", encoding="utf-8")
        with patch("dashboard.pruebas_locales.EXPORT", folder.parent):
            s = service.importar_exportacion(self.store, s["id"], "FIXTURE-01", "real")
            self.assertEqual(self.store.read(s["id"], s["ids"][0]), data)
            (folder / "eve.json").write_bytes(b"alterado")
            with self.assertRaises(ValueError):
                service.importar_exportacion(self.store, s["id"], "FIXTURE-01", "real")
        self.assertEqual(self.store.get(s["id"])["ids"], s["ids"])

    def test_importacion_invalida_no_reemplaza_fuente(self):
        s = self.campo()
        with self.assertRaises(ValueError):
            service.vincular_logs(self.store, s["id"], {"eve.json": b"[]"}, "real")
        self.assertFalse(self.store.get(s["id"])["ids"])

    def test_csv_neutraliza_formulas_en_texto(self):
        data = service.csv_resultados([{"detalle": "=CONTENIDO_FICTICIO", "respuesta": True}]).decode("utf-8-sig")
        self.assertIn("'=CONTENIDO_FICTICIO", data)

    def test_interrupcion_no_inicia_segunda_comprobacion(self):
        s = self.campo()
        service.configurar_alcance(self.store, s["id"], ["192.168.1.6", "192.168.1.7"], ["CAM-02"])
        s = service.guardar_plan(self.store, s["id"], {"casos": [{"id": "CAM-02"}]})
        entered, release = Event(), Event()
        def mock_http(*args):
            entered.set(); release.wait(5)
            return {"respuesta": True}
        with patch("simulator.campo.verificar_http", side_effect=mock_http) as check, ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(service.ejecutar, self.store, s["id"], confirmado=True, autorizacion=service.huella(s))
            try:
                self.assertTrue(entered.wait(5))
                service.recuperar_interrumpida(self.store, s["id"])
            finally:
                release.set()
            with self.assertRaises(ValueError):
                future.result(5)
            self.assertEqual(check.call_count, 1)
        self.assertEqual(self.store.get(s["id"])["estado"], "interrumpida")

    @unittest.skipUnless(importlib.util.find_spec("google") and importlib.util.find_spec("google.genai"), "Requiere SDK opcional")
    def test_analizador_envia_solo_dto_y_guarda_recomendaciones(self):
        from analizador_ia import analizar_evento
        from evaluation.privacy import analizar_sesion
        with patch("google.genai.Client") as client, patch("configuracion.credenciales", return_value=("FAKE_KEY", "modelo-fixture")):
            client.return_value.models.generate_content.return_value = SimpleNamespace(text="Recomendación ficticia")
            analizar_evento({"firma": "FAKE_SECRET 192.168.1.1", "cantidad_de_eventos": 1}, None)
            sent = client.return_value.models.generate_content.call_args.kwargs["contents"]
            self.assertNotIn("FAKE_SECRET", sent)
            self.assertNotIn("192.168", sent)
            s = self.store.create("Entorno privado", "sintetica")
            service.guardar_plan(self.store, s["id"], {"casos": [{"escenario": "SIM-01"}]})
            service.ejecutar(self.store, s["id"])
            analizar_sesion(self.store, s["id"])
            sent = client.return_value.models.generate_content.call_args.kwargs["contents"]
            self.assertNotIn("Entorno privado", sent)
            self.assertTrue(any(a["tipo"] == "analisis_ia" for a in self.store.get(s["id"])["artifacts"]))


class CorrelationContractsTest(unittest.TestCase):
    def test_puerto_direccion_intervalo_y_casos(self):
        p = {"destino": "192.168.1.6", "caso": "CAM-03", "puerto": 8080,
             "inicio_utc": "2026-11-30T10:00:02Z", "fin_utc": "2026-11-30T10:00:04Z"}
        e = {"src_ip": "192.168.1.6", "dst_ip": "192.168.1.8", "src_port": 8080, "dst_port": 50000,
             "timestamp": "2026-11-30T10:00:00Z", "protocol": "TCP", "source": "zeek", "type": "conn",
             "details": {"duration": 10}, "signature": None}
        self.assertEqual(correlacionar_eventos([p], [e], "192.168.1.8")["con_eventos"], 1)
        e["src_port"] = 9999
        self.assertEqual(correlacionar_eventos([p], [e], "192.168.1.8")["con_eventos"], 0)
        p["inicio_utc"] = "inválida"
        with self.assertRaises(ValueError):
            correlacionar_eventos([p], [e], "192.168.1.8")

    def test_ping_windows_argumentos_y_timeout(self):
        from simulator.campo import verificar_conectividad
        with patch("simulator.campo.platform.system", return_value="Windows"), \
             patch("simulator.campo.subprocess.run") as run:
            run.return_value.returncode = 0
            verificar_conectividad("192.168.1.6", "192.168.1.0/24")
        self.assertEqual(run.call_args.args[0], ["ping", "-n", "2", "-w", "2000", "192.168.1.6"])
        self.assertEqual(run.call_args.kwargs["timeout"], 10)
