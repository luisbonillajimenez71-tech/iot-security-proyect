"""Recorrido de entrega: sin conexiones ni dispositivos físicos."""
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation import service
from evaluation.demo import crear_demostracion
from evaluation.store import Store

ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


class OperatorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"LAB_DIR": str(self.root)})
        env.start()
        self.addCleanup(env.stop)
        self.store = Store(self.root / "evaluations")

    def test_red_configurable_y_entradas_invalidas(self):
        self.assertEqual(service.red_desde_evaluador("10.44.3.9/20"), ("10.44.0.0/20", "10.44.3.9"))
        for valor in ("10.44.3.9", "texto/16", "8.8.8.8/24", "10.44.3.255/24"):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                service.red_desde_evaluador(valor)

    def test_importacion_identica_no_duplica_ni_autoriza(self):
        s = self.store.create("Campo", "campo", "192.168.50.0/24", "192.168.50.10")
        archivos = {n: (ROOT / "data/demo" / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}
        uno = service.vincular_logs(self.store, s["id"], archivos, "real")
        dos = service.vincular_logs(self.store, s["id"], dict(reversed(list(archivos.items()))), "real")
        self.assertEqual(uno, dos)
        self.assertEqual(dos["alcance"]["destinos"], [])
        datos, manifiesto = service.exportar_inventario(dos)
        self.comprobar_exportacion(datos, manifiesto, "real", dos)

    def comprobar_exportacion(self, datos, manifiesto, procedencia, s):
        doc = json.loads(datos["inventario.json"])
        self.assertEqual(doc["sesion_id"], s["id"])
        self.assertEqual(doc["entorno"], s["entorno"])
        self.assertEqual(doc["procedencia"], procedencia)
        self.assertTrue(doc["fecha_utc"])
        self.assertTrue(doc["fuentes"])
        rows = list(csv.DictReader(io.StringIO(datos["inventario.csv"].decode("utf-8-sig"))))
        self.assertEqual(len(rows), doc["total_exportado"])
        for row in rows:
            self.assertEqual(row["sesion_id"], s["id"])
            self.assertEqual(row["procedencia"], procedencia)
        for linea in manifiesto.decode().splitlines():
            digest, nombre = linea.split("  ")
            self.assertEqual(hashlib.sha256(datos[nombre]).hexdigest(), digest)

    def test_exportacion_sintetica_filtrada_e_inmutable(self):
        s = crear_demostracion(self.store)
        antes = self.store.get(s["id"])
        datos, manifiesto = service.exportar_inventario(s, s["inventario"][:1])
        self.comprobar_exportacion(datos, manifiesto, "sintetica", s)
        self.assertEqual(json.loads(datos["inventario.json"])["total_exportado"], 1)
        self.assertEqual(self.store.get(s["id"]), antes)

    def test_monitor_acotado_sin_cargar_blob_completo(self):
        s = self.store.create("Campo", "campo", "10.44.0.0/20", "10.44.0.9")
        record = json.dumps({"timestamp": "2026-11-25T14:00:00Z", "event_type": "flow",
                             "src_ip": "10.44.0.9", "dest_ip": "10.44.0.10", "proto": "TCP"}).encode() + b"\n"
        data = record * (2 * 1024 * 1024 // len(record) + 100)
        aid = self.store.add(s["id"], "eve.json", "log_ids", data)["id"]
        s = self.store.mutate(s["id"], lambda d: d.update(ids=[aid]))
        with patch.object(self.store, "read", side_effect=AssertionError("No cargar archivos completos")):
            tail, parcial = self.store.preview(s["id"], aid)
            events, avisos = service.eventos_sesion_recientes(self.store, s)
        self.assertTrue(parcial)
        self.assertLessEqual(len(tail), 2 * 1024 * 1024)
        self.assertEqual(len(events), 1)
        self.assertTrue(any("parcial" in a for a in avisos))

    def test_preview_completa_rechaza_alteracion(self):
        s = self.store.create("Fixture", "sintetica")
        a = self.store.add(s["id"], "eve.json", "log_ids", b"{}")
        with self.store.connect() as db:
            db.execute("UPDATE artifacts SET data=? WHERE id=?", (b"[]", a["id"]))
        with self.assertRaises(ValueError):
            self.store.preview(s["id"], a["id"])

    @unittest.skipUnless(UI, "Requiere dependencias de interfaz")
    def test_creacion_campo_inventario_filtros_y_monitor(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=20)
        app.switch_page("sessions.py").run()
        next(x for x in app.selectbox if x.label == "Modalidad de la sesión").set_value("campo").run()
        next(x for x in app.text_input if x.label == "IP del evaluador / prefijo").set_value("10.44.3.9/20")
        next(x for x in app.button if x.label == "Crear sesión").click().run()
        self.assertFalse(app.exception)
        s = self.store.list()[0]
        self.assertEqual(s["alcance"]["subred"], "10.44.0.0/20")
        self.assertEqual(s["alcance"]["destinos"], [])
        demo = crear_demostracion(self.store)
        app.session_state["sesion_activa"] = demo["id"]
        app.switch_page("session_inventory.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 3)
        ip = demo["inventario"][0]["ip"]
        next(x for x in app.text_input if x.label == "Buscar IP en inventario").set_value(ip).run()
        self.assertGreater(len(app.dataframe[0].value), 0)
        self.assertTrue(all(ip in value for value in app.dataframe[0].value["Dirección IP"]))
        next(x for x in app.selectbox if x.label == "Protocolo del inventario").set_value("TCP").run()
        self.assertFalse(app.exception)
        app.switch_page("pages/4_Monitor_en_vivo.py").run()
        next(x for x in app.selectbox if x.label == "Fuente del monitor").set_value("Sesión almacenada").run()
        self.assertFalse(app.exception)
        self.assertEqual([t.label for t in app.tabs], ["Resumen", "Tráfico", "Comunicaciones", "Alertas IDS"])
        self.assertEqual(app.session_state["sesion_activa"], demo["id"])


if __name__ == "__main__":
    unittest.main()
