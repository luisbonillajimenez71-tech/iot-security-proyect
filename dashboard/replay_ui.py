"""Controles locales del reloj de reproducción del Monitor."""

from datetime import timedelta, timezone
from time import monotonic

import streamlit as st

from dashboard.ui import chips, seccion, vacio
from evaluation.replay import Cursor, FACTOR_BASE, VELOCIDADES, cargar_pista, fuentes_sinteticas


def _reproducir(duracion):
    st.session_state["demo_cursor"] = st.session_state["demo_cursor"].reproducir(monotonic(), duracion)


def _pausar():
    st.session_state["demo_cursor"] = st.session_state["demo_cursor"].pausar(monotonic())


def _reiniciar():
    st.session_state["demo_cursor"] = st.session_state["demo_cursor"].reiniciar()


def _cambiar_velocidad(clave):
    cursor = st.session_state["demo_cursor"]
    st.session_state["demo_cursor"] = cursor.cambiar_velocidad(st.session_state[clave], monotonic())


def preparar_reproduccion(store, sesion):
    clave = fuentes_sinteticas(sesion)
    clave_velocidad = f"demo_velocidad_{clave[1]}"
    cache = st.session_state.get("demo_pista")
    if cache is None or cache[0] != clave:
        cache = (clave, cargar_pista(store, sesion))
        st.session_state["demo_pista"] = cache
        st.session_state["demo_cursor"] = Cursor()
        st.session_state[clave_velocidad] = st.session_state["demo_cursor"].velocidad
    pista = cache[1]
    if not pista.eventos:
        vacio("Sin registros con hora reproducible", "La línea de tiempo necesita marcas válidas con zona horaria.")
        return None

    with st.container(key="demo_reproduccion"):
        seccion("Reproducción de tráfico sintético", icon="actividad")
        cursor = st.session_state["demo_cursor"]
        ahora = monotonic()
        reproducir, pausar, reiniciar, velocidad_col = st.columns([1, 1, 1, 1.25], vertical_alignment="bottom", gap="small")
        st.session_state.setdefault(clave_velocidad, cursor.velocidad)
        segundos = f"{60 / FACTOR_BASE:g}".replace(".", ",")
        velocidad_col.selectbox("Velocidad", VELOCIDADES, index=None, key=clave_velocidad,
                                help=f"Conserva el orden y los intervalos. A 1×, un minuto del registro dura {segundos} segundos en pantalla.",
                                format_func=lambda v: f"{v:g}×".replace(".", ","),
                                on_change=_cambiar_velocidad, args=(clave_velocidad,))
        en_curso = cursor.inicio is not None and cursor.posicion(ahora) < pista.duracion
        reproducir.button("Reproducir", key="demo_reproducir", icon=":material/play_arrow:", type="primary",
                          width="stretch", disabled=en_curso, on_click=_reproducir, args=(pista.duracion,))
        pausar.button("Pausar", key="demo_pausar", icon=":material/pause:", width="stretch", disabled=not en_curso,
                      on_click=_pausar)
        reiniciar.button("Reiniciar", key="demo_reiniciar", icon=":material/restart_alt:", width="stretch",
                         on_click=_reiniciar)
        if pista.omitidos:
            st.warning(f"Registros omitidos por fecha inválida o sin zona horaria: {pista.omitidos}.")
    return pista


def registros_reproducidos(pista):
    cursor = st.session_state["demo_cursor"]
    ahora = monotonic()
    pos = cursor.posicion(ahora)
    if pos is not None and pos >= pista.duracion and cursor.inicio is not None:
        st.session_state["demo_cursor"] = cursor.pausar(ahora)
        st.rerun()
    visibles = pista.visibles(pos)
    if pos is None:
        estado, fecha = "Lista para reproducir", "Inicio del registro"
    else:
        estado = "Reproducción finalizada" if pos >= pista.duracion else "Reproduciendo" if cursor.inicio is not None else "Reproducción en pausa"
        fecha = (pista.inicio + timedelta(seconds=min(pos, pista.duracion))).astimezone(timezone.utc).strftime("%H:%M:%S UTC")
    with st.container(key="demo_estado_reproduccion"):
        progreso, estado_col = st.columns([3, 2], gap="small", vertical_alignment="center")
        with progreso:
            st.progress(len(visibles) / len(pista.eventos), text=f"{len(visibles)} de {len(pista.eventos)} registros reproducidos")
        with estado_col:
            chips([(estado, "info"), (fecha, "neutral")])
    return visibles
