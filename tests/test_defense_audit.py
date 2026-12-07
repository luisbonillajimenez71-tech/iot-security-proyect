"""Regresiones de navegación y referencias reproducibles de la defensa."""

from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation import service
from evaluation.demo import abrir_demostracion
from evaluation.store import Store
from simulator.evaluador import ejecutar_plan


ROOT = Path(__file__).resolve().parents[1]
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


def sin_tiempos(medidas):
    return {k: v for k, v in medidas.items() if not k.endswith("_ms")}


class DefensaTest(unittest.TestCase):
    def test_conserva_resultados_deterministas_de_las_dos_referencias_sinteticas(self):
        anterior = json.loads((ROOT / "docs/experimento_sintetico_v2.json").read_text(encoding="utf-8"))
        demo = json.loads((ROOT / "docs/demo_offline_v2.json").read_text(encoding="utf-8"))
        plan = {"casos": [{k: caso[k] for k in ("escenario", "case_id", "nombre")} for caso in anterior["casos"]]}
        inicio = datetime.fromisoformat(demo["inicio_eventos_ficticios"])
        actual = ejecutar_plan(plan, inicio=inicio)
        self.assertEqual(sin_tiempos(actual["metricas"]), sin_tiempos(anterior["metricas"]))
        campos = ("escenario", "esperado", "detectado", "resultado", "eventos", "alertas", "categorias")
        for esperado, observado in zip(anterior["casos"], actual["casos"], strict=True):
            self.assertEqual([observado[k] for k in campos], [esperado[k] for k in campos])

        with tempfile.TemporaryDirectory() as base:
            store = Store(base)
            sesion = abrir_demostracion(store)
            self.assertEqual(sesion["matriz_confusion"], demo["matriz"])
            self.assertEqual(len(sesion["inventario"]), demo["inventario"])
            registros, avisos = service.eventos_sesion(store, sesion)
            self.assertEqual((len(registros), avisos), (demo["registros"], demo["avisos"]))
            clasificacion = service.metricas(sesion)["clasificacion_sintetica"]
            self.assertEqual(sin_tiempos(clasificacion), sin_tiempos(demo["metricas"]["clasificacion_sintetica"]))

    @unittest.skipUnless(UI, "Requiere dependencias de interfaz")
    def test_filtros_sobreviven_navegacion_y_la_reproduccion_usa_su_propio_ambito(self):
        from streamlit.testing.v1 import AppTest

        with tempfile.TemporaryDirectory() as lab, patch.dict(os.environ, {"LAB_DIR": lab}):
            store = Store()
            s = abrir_demostracion(store)
            base = store.db.read_bytes()
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)

            def control(tipo, etiqueta):
                return next(w for w in getattr(app, tipo) if w.label == etiqueta)

            def ir(pagina):
                app.switch_page(pagina).run(timeout=25)
                self.assertFalse(app.exception)

            control("text_input", "Buscar IP, firma o protocolo").set_value("192.0.2.1").run()
            control("multiselect", "Severidad").set_value(["Info"]).run()
            ir("pages/4_Monitor_en_vivo.py")
            control("selectbox", "Fuente del monitor").set_value("Sesión almacenada").run()
            control("text_input", "Filtrar por IP de origen o destino").set_value("192.0.2.2").run()
            control("selectbox", "Filtrar por protocolo").set_value("UDP").run()
            ir("session_inventory.py")
            control("text_input", "Buscar IP en inventario").set_value("192.0.2.3").run()
            ir("overview.py")
            self.assertEqual(control("text_input", "Buscar IP, firma o protocolo").value, "192.0.2.1")
            self.assertEqual(control("multiselect", "Severidad").value, ["Info"])
            ir("session_inventory.py")
            self.assertEqual(control("text_input", "Buscar IP en inventario").value, "192.0.2.3")
            ir("overview.py")
            control("button", "Iniciar o continuar demostración").click().run()
            self.assertEqual(control("text_input", "Buscar IP, firma o protocolo").value, "")
            control("button", "Siguiente").click().run()
            self.assertEqual(control("text_input", "Filtrar por IP de origen o destino").value, "")
            control("text_input", "Filtrar por IP de origen o destino").set_value("192.0.2.4").run()
            ir("evidence.py")
            self.assertEqual(app.session_state["demo_etapa"], 6)
            self.assertEqual(app.session_state["evidencias_vista"], "Análisis con IA")
            control("button", "Salir").click().run()
            ir("pages/4_Monitor_en_vivo.py")
            self.assertEqual(control("selectbox", "Fuente del monitor").value, "Sesión almacenada")
            self.assertEqual(control("text_input", "Filtrar por IP de origen o destino").value, "192.0.2.2")
            self.assertEqual(control("selectbox", "Filtrar por protocolo").value, "UDP")
            self.assertEqual(app.session_state["sesion_activa"], s["id"])
            self.assertEqual(store.db.read_bytes(), base)
