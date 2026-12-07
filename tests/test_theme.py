"""Regresiones de tema, contraste y composición sin servicios externos."""

import importlib.util
from pathlib import Path
import unittest


UI = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
ROOT = Path(__file__).resolve().parents[1]


def luminancia(color):
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lineales = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in canales]
    return sum(c * peso for c, peso in zip(lineales, (.2126, .7152, .0722)))


def contraste(primero, segundo):
    oscuro, claro = sorted((luminancia(primero), luminancia(segundo)))
    return (claro + .05) / (oscuro + .05)


@unittest.skipUnless(UI, "Requiere dependencias de interfaz")
class TemaTest(unittest.TestCase):
    def test_contraste_aa_en_texto_estados_y_accion_en_ambas_paletas(self):
        from dashboard.theme import paleta

        fondos = ("bg", "surface", "raised", "sidebar", "nav-current")
        tintas = ("text", "muted", "accent", "trace", "error", "warning", "success", "severity-low")
        for tema in ("light", "dark"):
            p = paleta(tema)
            for fondo in fondos:
                for tinta in tintas:
                    with self.subTest(tema=tema, fondo=fondo, tinta=tinta):
                        self.assertGreaterEqual(contraste(p[tinta], p[fondo]), 4.5)
                self.assertGreaterEqual(contraste(p["control-border"], p[fondo]), 3)
            self.assertGreaterEqual(contraste(p["on-accent"], p["action"]), 4.5)
            self.assertGreaterEqual(contraste(p["text"], p["selection"]), 4.5)

    def test_series_compartidas_y_matriz_legibles_en_los_dos_temas(self):
        from dashboard.theme import ESCALA_MATRIZ, SERIES, TEXTO_MATRIZ, paleta

        for tema in ("light", "dark"):
            p = paleta(tema)
            for tinta in SERIES.values():
                for fondo in (p["surface"], p["bg"]):
                    with self.subTest(tema=tema, tinta=tinta, fondo=fondo):
                        self.assertGreaterEqual(contraste(tinta, fondo), 3)
        for relleno in ESCALA_MATRIZ:
            self.assertGreaterEqual(contraste(TEXTO_MATRIZ, relleno), 4.5)

    def test_selector_local_y_grafico_adaptable_en_streamlit(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_string('''
from dashboard.theme import selector_apariencia
from dashboard.ui import grafico_ranking, icono, iniciar_pagina
selector_apariencia(icono)
iniciar_pagina("Fixture", "Tema")
grafico_ranking({"Categoría ficticia": 3}, clave="fixture")
''').run(timeout=20)

        self.assertFalse(app.exception)
        html = next(m.proto.body for m in app.get("html") if 'data-soc-theme-seed' in m.proto.body)
        marca = html.split("<script>", 1)[0]
        for modo in ("light", "dark"):
            self.assertIn(f'data-{modo}="', marca)
        self.assertNotIn("<button", marca)
        self.assertIn('[data-testid="stHeader"] [data-testid="stToolbarActions"]', html)
        self.assertEqual(len(app.button), 0)  # No hay widgets Python que se ejecuten al alternar.
        self.assertEqual(app.get("plotly_chart")[0].proto.theme, "streamlit")
