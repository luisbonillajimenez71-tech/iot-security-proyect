"""Demostración reproducible sin red, credenciales ni sensores físicos."""
import hashlib
import importlib.util
import io
import ipaddress
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import csv

from evaluation.demo import crear_demostracion, matriz_confusion
from evaluation.store import Store
from evaluation import service
from evaluation.privacy import resumen_sesion, sanitizar
from evaluation.traffic import filtrar_registros, comunicaciones, fechas_locales, eventos_a_monitor

ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


class DemoFlowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, {"LAB_DIR": str(self.root)})
        env.start(); self.addCleanup(env.stop)
        self.store = Store(self.root / "evaluations")

    def demo(self):
        with patch("socket.create_connection", side_effect=AssertionError("Sin red")), \
             patch("subprocess.run", side_effect=AssertionError("Sin comandos")), \
             patch("simulator.generador_ia.generar_plan", side_effect=AssertionError("Sin Gemini")):
            return crear_demostracion(self.store)

    def test_demo_aislada_no_modifica_sesion_real(self):
        real = self.store.create("Campo", "campo", "192.168.1.0/24", "192.168.1.10")
        s = self.demo()
        self.assertEqual(self.store.get(real["id"]), real)
        self.assertTrue(s["demostracion"])
        self.assertEqual(s["modalidad"], "sintetica")
        self.assertEqual(s["alcance"]["destinos"], [])
        self.assertFalse(s["live"])
        with self.assertRaises(ValueError):
            service.vincular_logs(self.store, s["id"], {"eve.json": b"{}"}, "real")

    def test_matriz_y_metricas_provienen_de_ejecucion(self):
        s = self.demo()
        rows = s["runs"][-1]["resultados"]
        matrix = matriz_confusion(rows)
        self.assertEqual(matrix, s["matriz_confusion"])
        self.assertEqual(sum(matrix.values()), len(rows))
        for row in rows:
            expected = {(True, True): "VP", (True, False): "FN", (False, True): "FP", (False, False): "VN"}[(row["esperado"], row["detectado"])]
            self.assertEqual(row["resultado"], expected)
        self.assertEqual(next(r for r in rows if r["escenario"] == "SIM-05")["resultado"], "FN")
        self.assertEqual(service.metricas(s)["clasificacion_sintetica"]["total"], len(rows))

    def test_eventos_reproducibles_validos_e_inventario_ficticio(self):
        first, second = self.demo(), self.demo()
        self.assertEqual([self.store.read(first["id"], a) for a in first["ids"]],
                         [self.store.read(second["id"], a) for a in second["ids"]])
        events, errors = service.eventos_sesion(self.store, first)
        self.assertTrue(events)
        self.assertEqual(errors, [])
        for aid in first["ids"]:
            for line in self.store.read(first["id"], aid).splitlines():
                self.assertIs(json.loads(line)["synthetic"], True)
        self.assertTrue(first["inventario"])
        for d in first["inventario"]:
            ip = ipaddress.ip_address(d["ip"])
            self.assertTrue(any(ip in ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24")))
        self.assertEqual(first["inventario_procedencia"], "sintetica")

    def test_recomendaciones_offline_y_contexto_no_confirman_vulnerabilidad(self):
        s = self.demo()
        self.assertEqual(s["recomendaciones_offline"]["tipo"], "ejemplo_offline_predefinido")
        dto = resumen_sesion(s)
        self.assertEqual(dto["contexto"]["tipo_datos"], "sinteticos")
        self.assertEqual(dto["contexto"]["alertas_ids"], "sinteticas")
        self.assertEqual(dto["contexto"]["vulnerabilidades_confirmadas"], 0)
        self.assertNotIn(s["entorno"], json.dumps(dto))
        injected = sanitizar({"contexto": {"vulnerabilidades_confirmadas": 999, "tipo_datos": "sinteticos"}})
        self.assertEqual(injected["contexto"]["vulnerabilidades_confirmadas"], 0)

    def test_evidencias_exportables_verifican_sus_hashes(self):
        s = self.demo()
        with zipfile.ZipFile(io.BytesIO(self.store.bundle(s["id"]))) as archive:
            for line in archive.read("SHA256SUMS.txt").decode().splitlines():
                digest, path = line.split("  ", 1)
                self.assertEqual(hashlib.sha256(archive.read(path)).hexdigest(), digest)
            names = archive.namelist()
            self.assertTrue(any("recomendaciones_offline.json" in n for n in names))
            self.assertTrue(any("matriz_confusion.json" in n for n in names))
            self.assertIn("metricas.csv", names)

    def test_muestras_demo_sin_avisos_fixtures_originales_se_conservan(self):
        from core import process
        demo, errors = process(ROOT / "data/demo/eve.json", ROOT / "data/demo/zeek_conn.json")
        sample, warnings = process(ROOT / "data/sample/eve.json", ROOT / "data/sample/zeek_conn.json")
        self.assertEqual(len(demo), len(sample))
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 2)

    def test_filtros_comunicaciones_y_fechas_no_fabrican_registros(self):
        rows = [{"origen": "192.0.2.1", "destino": "198.51.100.1", "protocolo": "TCP", "hora": "2026-11-25 10:00:00"},
                {"origen": "192.0.2.2", "destino": "198.51.100.1", "protocolo": "UDP", "hora": "inválida"}]
        selected = filtrar_registros(rows, "192.0.2.1", "TCP")
        self.assertEqual(len(selected), 1)
        self.assertEqual(comunicaciones(selected)[0]["Registros"], 1)
        dates = fechas_locales(rows, "America/Santo_Domingo")
        self.assertTrue(dates[0]["timestamp"].endswith("-04:00"))
        self.assertIsNone(dates[1]["timestamp"])

    def test_nuevos_escenarios_tienen_resultados_y_fichas(self):
        from simulator.escenarios import catalogo_visual
        s = self.demo()
        codes = {r["escenario"] for r in s["runs"][-1]["resultados"]}
        self.assertTrue({"SIM-08", "SIM-09", "SIM-10", "SIM-11", "SIM-12"}.issubset(codes))
        self.assertEqual(len(catalogo_visual("campo")), 4)
        self.assertTrue(all(r["Limitaciones"] for r in catalogo_visual("sintetica")))

    def test_csv_metricas_incluye_denominadores_y_origen(self):
        s = self.demo()
        rows = list(csv.DictReader(io.StringIO(service.csv_metricas(s).decode("utf-8-sig"))))
        ratio = next(r for r in rows if r["metrica"] == "clasificacion_sintetica.precision")
        matrix = s["matriz_confusion"]
        self.assertEqual(int(ratio["numerador"]), matrix["VP"])
        self.assertEqual(int(ratio["denominador"]), matrix["VP"] + matrix["FP"])
        self.assertIn("sintéticos", ratio["origen"])

    def test_contexto_distingue_campo_y_historicos_sin_vulnerabilidad_confirmada(self):
        s = self.store.create("Campo ficticio de prueba", "campo", "192.168.1.0/24", "192.168.1.10")
        def preparar(doc):
            doc.update(estado="completada", ids=["referencia-fixture"], procedencia="real")
            doc["runs"].append({"id": "fixture", "resultados": [{"respuesta": True}],
                                "correlacion": {"estado": "calculada", "con_eventos": 1, "con_alertas": 0, "alertas_unicas": 0}})
        s = self.store.mutate(s["id"], preparar)
        dto = resumen_sesion(s)
        self.assertEqual(dto["contexto"]["tipo_datos"], "resultados_campo")
        self.assertEqual(dto["contexto"]["registros"], "historicos")
        self.assertEqual(dto["contexto"]["disponibilidad_servicios"], "evaluada")
        self.assertEqual(dto["contexto"]["vulnerabilidades_confirmadas"], 0)

    @unittest.skipUnless(UI, "Dependencias UI opcionales")
    def test_seleccion_persistente_entre_modulos_con_dos_sesiones(self):
        from streamlit.testing.v1 import AppTest
        first = self.store.create("A", "sintetica")
        self.store.create("B", "sintetica")
        app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        app.switch_page("sessions.py").run()
        next(x for x in app.selectbox if x.label == "Sesión de evaluación").set_value(first["id"]).run()
        for page in ("security_tests.py", "session_inventory.py", "evidence.py"):
            app.switch_page(page).run()
            self.assertEqual([e.message for e in app.exception], [])
            self.assertEqual(app.session_state["sesion_activa"], first["id"])

    @unittest.skipUnless(UI, "Dependencias UI opcionales")
    def test_botones_de_estado_vacio_navegan_a_crear_sesion(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        app.switch_page("security_tests.py").run()
        next(x for x in app.button if x.label == "Crear una sesión").click().run()
        self.assertEqual([e.message for e in app.exception], [])
        self.assertTrue(any(x.label == "Crear sesión" for x in app.button))

    @unittest.skipUnless(UI, "Dependencias UI opcionales")
    def test_flujo_guiado_demo_completo_y_exportacion_desde_ui(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        next(x for x in app.button if x.label == "Crear demostración offline").click().run(timeout=30)
        self.assertEqual([e.message for e in app.exception], [])
        self.assertEqual([e.value for e in app.error], [])
        sid = app.session_state["sesion_activa"]
        self.assertTrue(self.store.get(sid)["demostracion"])
        self.assertEqual(app.radio[0].value, "Sesión de evaluación")
        next(x for x in app.button if x.label == "2. Monitorear e identificar dispositivos").click().run()
        self.assertEqual([e.message for e in app.exception], [])
        self.assertTrue(app.dataframe)
        self.assertEqual(app.session_state["sesion_activa"], sid)
        app.switch_page("security_tests.py").run()
        self.assertEqual([e.message for e in app.exception], [])
        self.assertTrue(app.get("plotly_chart"))
        app.switch_page("evidence.py").run()
        next(x for x in app.button if x.label == "Preparar paquete ZIP con SHA-256").click().run()
        self.assertEqual([e.message for e in app.exception], [])
        labels = {x.proto.label for x in app.get("download_button")}
        self.assertIn("Descargar manifiesto de integridad", labels)
        self.assertEqual(app.session_state["sesion_activa"], sid)

    @unittest.skipUnless(UI, "Dependencias UI opcionales")
    def test_monitor_de_sesion_sintetica_y_filtros(self):
        from streamlit.testing.v1 import AppTest
        s = self.demo()
        for name, value in (("simulator.monitor_vivo.REGISTRO", self.root / "ausente-trafico"),
                            ("simulator.alertas_vivo.REGISTRO_IDS", self.root / "ausente-ids")):
            mock = patch(name, value)
            mock.start(); self.addCleanup(mock.stop)
        app = AppTest.from_file(str(ROOT / "dashboard/pages/4_Monitor_en_vivo.py")).run(timeout=20)
        next(x for x in app.selectbox if x.label == "Fuente del monitor").set_value("Sesión almacenada").run()
        self.assertEqual([e.message for e in app.exception], [])
        self.assertTrue(any(x.value == "Alertas IDS sintéticas" for x in app.header))
        next(x for x in app.text_input if x.label.startswith("Filtrar por IP")).set_value("NO_EXISTE").run()
        self.assertEqual([e.message for e in app.exception], [])
        self.assertEqual(app.session_state["sesion_activa"], s["id"])
