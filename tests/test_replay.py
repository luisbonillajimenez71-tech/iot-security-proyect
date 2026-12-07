"""Regresiones del reloj virtual y la selección de registros sintéticos."""

import tempfile
import unittest

from evaluation.demo import crear_demostracion
from evaluation.replay import Cursor, cargar_pista, fuentes_sinteticas, ordenar_eventos
from evaluation.store import Store


class ReplayTest(unittest.TestCase):
    def test_reproduce_timestamps_originales_con_empates_y_descarta_fechas_invalidas(self):
        eventos = [{"id": k, "timestamp": t} for k, t in (
            ("b", "2026-11-25T14:01:00+00:00"), ("a", "2026-11-25T10:00:00-04:00"),
            ("c", "2026-11-25T14:01:00+00:00"), ("inválida", "2026-11-25T14:00:00"),
            ("inválida2", None),
        )]
        pista = ordenar_eventos(eventos)
        self.assertEqual(pista.tiempos, (0, 60, 60))
        self.assertEqual(pista.omitidos, 2)
        self.assertEqual(pista.visibles(None), ())
        self.assertEqual([e["id"] for e in pista.visibles(59.9)], ["a"])
        self.assertEqual([e["id"] for e in pista.visibles(60)], ["a", "b", "c"])

    def test_pausa_velocidad_reinicio_y_fin_con_reloj_controlado(self):
        cursor = Cursor().reproducir(10, 500)
        self.assertEqual(cursor.posicion(12.5), 60)
        rapido = cursor.cambiar_velocidad(2, 12.5)
        self.assertEqual(rapido.posicion(13.5), 108)
        pausa = rapido.pausar(13.5)
        self.assertEqual(pausa.posicion(600), 108)
        self.assertEqual(pausa.reproducir(600, 500).posicion(601), 156)
        self.assertIsNone(pausa.reiniciar().posicion(601))
        self.assertEqual(pausa.reiniciar().velocidad, 2)
        self.assertEqual(Cursor(segundos=500).reproducir(600, 500).posicion(600), 0)

    def test_reproduce_solo_logs_generados_por_la_ejecucion_y_verifica_su_integridad(self):
        with tempfile.TemporaryDirectory() as base:
            store = Store(base)
            sesion = crear_demostracion(store)
            sid = sesion["id"]
            _, rid, ids = fuentes_sinteticas(sesion)
            otro = store.add(sid, "carga.json", "fixture", b"{}")
            pista = cargar_pista(store, {**store.get(sid), "ids": [otro["id"]]})
            self.assertTrue(pista.eventos)
            self.assertEqual(rid, sesion["runs"][-1]["id"])
            with self.assertRaisesRegex(ValueError, "procedencia sintética"):
                cargar_pista(store, {**sesion, "procedencia": "real"})
            with self.assertRaisesRegex(ValueError, "referencias ajenas"):
                cargar_pista(store, {**store.get(sid), "runs": [{**sesion["runs"][-1], "fuentes_ids": [otro["id"]]}]})
            with store.connect() as db:
                db.execute("UPDATE artifacts SET data=? WHERE id=?", (b"{}", ids[0]))
            with self.assertRaisesRegex(ValueError, "integridad"):
                cargar_pista(store, sesion)
