"""Une la configuración nativa de Streamlit y los tokens de presentación SOC."""

from base64 import b64encode
from functools import lru_cache
from pathlib import Path
import tomllib

import streamlit as st


RAIZ = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).with_name("assets")

# Los dos temas comparten los roles. El contraste de cada pareja se prueba localmente.
_NATIVOS = {
    "bg": "backgroundColor", "surface": "secondaryBackgroundColor", "text": "textColor",
    "accent": "primaryColor", "control-border": "borderColor", "border": "dataframeBorderColor",
    "raised": "dataframeHeaderBackgroundColor", "success": "greenTextColor",
    "warning": "yellowTextColor", "error": "redTextColor", "nav-current": "blueBackgroundColor",
}
_SOC = {
    #                                    claro              oscuro
    "muted":                          ("#4B5C72",         "#AAB9CE"),
    "trace":                          ("#0A776D",         "#2DD4BF"),
    "action":                         ("#2563EB",         "#3B82F6"),
    "on-accent":                      ("#FFFFFF",         "#090E17"),
    "selection":                      ("#D3E6FF",         "#283F63"),
    "severity-low":                   ("#4357A3",         "#A6B8F8"),
    "shadow-ink":                     ("rgb(21 47 78 / 7%)", "rgb(0 0 0 / 22%)"),
}


@lru_cache(maxsize=1)
def _configuracion():
    with (RAIZ / ".streamlit" / "config.toml").open("rb") as archivo:
        return tomllib.load(archivo)["theme"]


def paleta(modo):
    configuracion = _configuracion()[modo]
    tokens = {rol: configuracion[clave] for rol, clave in _NATIVOS.items()}
    tokens["sidebar"] = configuracion["sidebar"]["backgroundColor"]
    indice = 0 if modo == "light" else 1
    return {**tokens, **{rol: tonos[indice] for rol, tonos in _SOC.items()}}


# Colores de datos con contraste gráfico en cualquier tema. Un color fijo comunica
# la misma categoría antes y después del cambio, también en la leyenda HTML.
SERIES = dict(zip(("blue", "teal", "violet", "gray", "red", "amber", "green", "indigo", "pink", "steel"),
                  _configuracion()["chartCategoricalColors"], strict=True))
ESCALA_MATRIZ = ["#25518A", "#24466F", "#142E50"]
TEXTO_MATRIZ = "#F1F5F9"


@lru_cache(maxsize=1)
def css_tokens():
    claro, oscuro = paleta("light"), paleta("dark")
    # .stApp hereda color-scheme del tema activo de Streamlit. CSS se actualiza
    # con la misma selección nativa, incluso en un cambio sin rerun de Python.
    base = "\n".join(f"--soc-{rol}: {valor};" for rol, valor in oscuro.items())
    colores = "\n".join(f"--soc-{rol}: light-dark({valor}, {oscuro[rol]});" for rol, valor in claro.items())
    return f"<style>.stApp {{{base}}} @supports (color: light-dark(white, black)) {{.stApp {{{colores}}}}}</style>"


def selector_apariencia(icono):
    iconos = []
    for modo, simbolo in (("light", "sol"), ("dark", "luna")):
        svg = icono(simbolo).replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
        iconos.append(f'data-{modo}="{b64encode(svg.encode("utf-8")).decode("ascii")}"')
    script = (ASSETS / "theme-switch.js").read_text(encoding="utf-8")
    # El cuerpo solo aporta iconos estáticos. El adaptador monta los controles en el encabezado.
    st.html(f'<span hidden data-soc-theme-seed {" ".join(iconos)}></span><script>{script}</script>',
            unsafe_allow_javascript=True)
