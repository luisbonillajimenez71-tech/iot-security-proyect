"""Regresiones de Gemini y evidencias con un proveedor simulado y datos ficticios."""
import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from evaluation.gemini import ErrorGemini, comprobar_conectividad, error_publico
from evaluation.privacy import analizar_sesion, leer_analisis
from evaluation.store import Store

ROOT = Path(__file__).resolve().parents[1]
SDK = importlib.util.find_spec("google") and importlib.util.find_spec("google.genai")
UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))


@unittest.skipUnless(SDK, "Requiere SDK de Gemini para simular su API")
class GeminiContractsTest(unittest.TestCase):
    def test_codigos_publicos_sin_datos_del_proveedor(self):
        from google.genai.errors import APIError
        detalle = {"error": {"details": [{"reason": "API_KEY_INVALID"}], "message": "CREDENCIAL_FICTICIA"}}
        casos = [(APIError(400, detalle), "credencial"), (APIError(404, {}), "modelo"),
                 (APIError(429, {}), "cuota"), (APIError(503, {}), "servicio"),
                 (TimeoutError("CREDENCIAL_FICTICIA"), "timeout"), (ConnectionError("CREDENCIAL_FICTICIA"), "conexion")]
        for error, motivo in casos:
            with self.subTest(motivo=motivo):
                publico = error_publico(error)
                self.assertEqual(publico.motivo, motivo)
                self.assertNotIn("CREDENCIAL_FICTICIA", str(publico))

    def test_comprobacion_usa_modelo_configurado_y_solo_datos_ficticios(self):
        with patch("configuracion.credenciales", return_value=("CLAVE_FICTICIA", "models/modelo-fixture")), \
             patch("google.genai.Client") as client:
            generate = client.return_value.models.generate_content
            generate.return_value = SimpleNamespace(text="OK")
            self.assertEqual(comprobar_conectividad(), "models/modelo-fixture")
            self.assertEqual(generate.call_args.kwargs["model"], "models/modelo-fixture")
            self.assertEqual(json.loads(generate.call_args.kwargs["contents"]), {"prueba": "ficticia", "figuras": 2})
            client.return_value.close.assert_called_once()
        with patch("configuracion.credenciales", side_effect=ValueError("CLAVE_FICTICIA")), patch("google.genai.Client") as client:
            with self.assertRaises(ErrorGemini) as caught:
                comprobar_conectividad()
            self.assertEqual(caught.exception.motivo, "credencial")
            client.assert_not_called()

    def test_lee_legacy_y_rechaza_evidencia_alterada_en_almacen_temporal(self):
        with TemporaryDirectory() as root:
            store = Store(Path(root))
            sid = store.create("Laboratorio ficticio", "sintetica")["id"]
            previo = store.add(sid, "recomendaciones.txt", "analisis_ia", b"Respuesta anterior ficticia")
            self.assertTrue(leer_analisis(store, sid, previo)["legado"])
            self.assertIsNone(leer_analisis(store, sid, previo)["ejecucion"])
            with store.connect() as db:
                db.execute("UPDATE artifacts SET data=? WHERE id=?", (b"fixture alterado", previo["id"]))
            with self.assertRaisesRegex(ValueError, "integridad"):
                leer_analisis(store, sid, previo)


@unittest.skipUnless(SDK and UI, "Requiere Streamlit, Plotly y SDK de Gemini")
class GeminiDemoFlowTest(unittest.TestCase):
    def test_configuracion_comprueba_solo_al_pulsar_y_conserva_el_estado(self):
        from streamlit.testing.v1 import AppTest
        with TemporaryDirectory() as root, patch.dict(os.environ, {"LAB_DIR": root}), \
             patch("configuracion.credenciales", return_value=("CLAVE_FICTICIA", "modelo-fixture")), \
             patch("google.genai.Client") as client:
            generate = client.return_value.models.generate_content
            generate.return_value = SimpleNamespace(text="OK")
            app = AppTest.from_file(str(ROOT / "dashboard/settings.py")).run(timeout=25)
            generate.assert_not_called()
            next(b for b in app.button if b.label == "Comprobar conexión con Gemini").click().run(timeout=25)
            self.assertFalse(app.exception)
            self.assertTrue(any("Conexión comprobada" in m.value for m in app.markdown))
            app.run(timeout=25)
            self.assertTrue(any("Conexión comprobada" in m.value for m in app.markdown))
            generate.assert_called_once()

    def test_plan_hallazgo_y_sesion_persisten_sin_consultas_implicitas(self):
        from streamlit.testing.v1 import AppTest

        solicitudes = []

        def responder(*, model, contents, config):
            self.assertEqual(model, "modelo-fixture")
            dto = json.loads(contents)
            solicitudes.append(dto)
            if "catalogo" in dto:
                return SimpleNamespace(text=json.dumps({"casos": [{"escenario": "SIM-01"}] * dto["cantidad"]}))
            codigo = "SESION" if dto["formato"] == "resumen_sesion_v1" else "HALLAZGO"
            return SimpleNamespace(text=f"RESPUESTA_FICTICIA_{codigo}_{len(solicitudes)}")

        def boton(app, etiqueta):
            return next(b for b in app.button if b.label == etiqueta)

        def visible(app, texto):
            self.assertFalse(app.exception)
            self.assertTrue(any(texto in m.value for m in app.markdown), texto)

        with TemporaryDirectory() as root, patch.dict(os.environ, {"LAB_DIR": root}), \
             patch("configuracion.credenciales", return_value=("CLAVE_FICTICIA", "modelo-fixture")), \
             patch("google.genai.Client") as client:
            client.return_value.models.generate_content.side_effect = responder
            app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=25)
            boton(app, "Iniciar o continuar demostración").click().run(timeout=25)
            self.assertEqual(len(solicitudes), 0)
            sid = app.session_state["sesion_activa"]
            store = Store()
            ejecucion = store.get(sid)["runs"][-1]["id"]

            app.switch_page("security_tests.py").run(timeout=25)
            boton(app, "Generar plan sintético con Gemini").click().run(timeout=25)
            self.assertEqual(store.get(sid)["plan"]["origen"], "gemini")
            self.assertEqual(len(store.get(sid)["runs"]), 1)
            self.assertEqual(len(solicitudes), 1)

            app.switch_page("overview.py").run(timeout=25)
            boton(app, "Abrir análisis con Gemini").click().run(timeout=25)
            boton(app, "Analizar hallazgo con Gemini").click().run(timeout=25)
            visible(app, "RESPUESTA_FICTICIA_HALLAZGO_2")
            hallazgos = next(s for s in app.selectbox if s.label == "Hallazgo a analizar:")
            hallazgos.set_value(1).run(timeout=25)
            self.assertFalse(any("RESPUESTA_FICTICIA_HALLAZGO_2" in m.value for m in app.markdown))
            next(s for s in app.selectbox if s.label == "Hallazgo a analizar:").set_value(0).run(timeout=25)
            visible(app, "RESPUESTA_FICTICIA_HALLAZGO_2")
            self.assertEqual(solicitudes[1]["contexto"]["tipo_datos"], "sinteticos")
            self.assertGreater(solicitudes[1]["cantidad"], 0)
            self.assertEqual(len(solicitudes), 2)

            boton(app, "Analizar resumen sanitizado con Gemini").click().run(timeout=25)
            visible(app, "RESPUESTA_FICTICIA_SESION_3")
            self.assertTrue(solicitudes[2]["escenarios"])
            self.assertEqual(sum(sum(v.values()) for v in solicitudes[2]["escenarios"].values()),
                             len(store.get(sid)["runs"][-1]["resultados"]))
            app.switch_page("evidence.py").run(timeout=25)
            visible(app, "RESPUESTA_FICTICIA_SESION_3")
            boton(app, "Volver a consultar Gemini para esta ejecución").click().run(timeout=25)
            visible(app, "RESPUESTA_FICTICIA_SESION_4")
            nuevo_app = AppTest.from_file(str(ROOT / "dashboard/evidence.py")).run(timeout=25)
            visible(nuevo_app, "RESPUESTA_FICTICIA_SESION_4")
            self.assertEqual(len(solicitudes), 4)

            artefactos = [a for a in store.get(sid)["artifacts"] if a["tipo"] == "analisis_ia"]
            self.assertEqual(len(artefactos), 3)
            self.assertTrue(all(leer_analisis(store, sid, a)["ejecucion"] == ejecucion for a in artefactos))
            anterior = next(a for a in artefactos if leer_analisis(store, sid, a)["respuesta"] == "RESPUESTA_FICTICIA_SESION_3")
            nuevo_app.selectbox(key=f"ia_historial_{sid}").set_value(anterior["id"]).run(timeout=25)
            visible(nuevo_app, "RESPUESTA_FICTICIA_SESION_3")
            visible(nuevo_app, "Integridad SHA-256 verificada")
            self.assertNotIn(sid, json.dumps(solicitudes))
            self.assertNotIn(ejecucion, json.dumps(solicitudes))
            self.assertNotIn("192.0.2.", json.dumps(solicitudes))
            self.assertNotIn("CLAVE_FICTICIA", json.dumps(solicitudes))

    def test_reconsulta_fallida_conserva_analisis_anterior(self):
        from streamlit.testing.v1 import AppTest
        from evaluation.demo import crear_demostracion
        with TemporaryDirectory() as root, patch.dict(os.environ, {"LAB_DIR": root}), \
             patch("analizador_ia.analizar_con_modelo", return_value=("ANALISIS_ANTERIOR_FICTICIO", "modelo-fixture")):
            store = Store()
            sid = crear_demostracion(store)["id"]
            previo = analizar_sesion(store, sid)
            app = AppTest.from_file(str(ROOT / "dashboard/evidence.py")).run(timeout=25)
            with patch("analizador_ia.analizar_con_modelo", side_effect=ErrorGemini("cuota", "Cuota agotada en fixture")):
                next(b for b in app.button if b.label.startswith("Volver a consultar Gemini para esta ejecución")).click().run(timeout=25)
            self.assertTrue(any("Cuota agotada" in e.value for e in app.error))
            self.assertTrue(any("ANALISIS_ANTERIOR_FICTICIO" in m.value for m in app.markdown))
            self.assertEqual([a for a in store.get(sid)["artifacts"] if a["tipo"] == "analisis_ia"], [previo])
