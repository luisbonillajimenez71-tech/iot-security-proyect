"""Recorrido de la defensa sobre las mismas páginas y la misma sesión sintética."""

from html import escape
from time import monotonic

import streamlit as st

from dashboard.ui import chips, seccion

PESTANAS_PRUEBAS = ("1 · Preparar alcance y plan", "2 · Revisar plan", "3 · Ejecutar", "4 · Resultados e IDS")
PESTANAS_EVIDENCIAS = ("Resultados experimentales", "Artefactos e integridad", "Exportaciones", "Análisis con IA")

# Etiqueta, página Streamlit, ruta y pestaña enfocada. La última etapa conserva
# también la pestaña de comprobación de evidencias de la misma página.
RECORRIDO = (
    ("Dashboard y visualizaciones", "overview.py", "", None),
    ("Monitoreo simulado de tráfico", "pages/4_Monitor_en_vivo.py", "monitor", None),
    ("Inventario de direcciones observadas", "session_inventory.py", "session_inventory", None),
    ("Planificación de escenarios", "security_tests.py", "security_tests", PESTANAS_PRUEBAS[0]),
    ("Ejecución de escenarios sintéticos", "security_tests.py", "security_tests", PESTANAS_PRUEBAS[2]),
    ("Resultados y correlación sintética", "security_tests.py", "security_tests", PESTANAS_PRUEBAS[3]),
    ("Análisis con Gemini", "evidence.py", "evidence", PESTANAS_EVIDENCIAS[3]),
    ("Recomendaciones defensivas", "evidence.py", "evidence", PESTANAS_EVIDENCIAS[3]),
    ("Exportación y verificación", "evidence.py", "evidence", PESTANAS_EVIDENCIAS[2]),
)


def sesion_demo():
    return st.session_state.get("demo_sesion")


def etapa_demo():
    return st.session_state.get("demo_etapa") if sesion_demo() else None


def enfocar_pestana(clave):
    pendiente = st.session_state.pop(f"demo_enfocar_{clave}", None)
    if pendiente is not None:
        st.session_state[clave] = pendiente


def acceso_demostracion():
    if sesion_demo():
        return
    with st.container(key="demo_entrada", horizontal=True, horizontal_alignment="distribute",
                      vertical_alignment="center", gap="small"):
        seccion("Demostración interactiva", "Recorre una evaluación con datos ficticios. El análisis con Gemini es opcional.", icon="actividad")
        if st.button("Iniciar o continuar demostración", type="primary", icon=":material/play_arrow:"):
            from dashboard.workspace import abrir_almacen, accion
            from evaluation.demo import abrir_demostracion

            store = abrir_almacen()
            sesion = accion(abrir_demostracion, store) if store else None
            if sesion:
                st.session_state["demo_sesion_anterior"] = st.session_state.get("sesion_activa")
                st.session_state["demo_sesion"] = sesion["id"]
                st.session_state["sesion_activa"] = sesion["id"]
                st.session_state["demo_etapa"] = 0
                st.session_state["dashboard_vista"] = "Resumen"
                st.rerun()


def _enfocar(ruta, tab):
    if tab:
        clave = "pruebas_vista" if ruta == "security_tests" else "evidencias_vista"
        st.session_state[f"demo_enfocar_{clave}"] = tab
    if ruta == "":
        st.session_state["dashboard_vista"] = "Resumen"


def _ir(numero, ruta_actual):
    st.session_state["demo_etapa"] = numero
    _, destino, ruta, tab = RECORRIDO[numero]
    _enfocar(ruta, tab)
    if ruta != ruta_actual:
        st.switch_page(destino)
    st.rerun()


def _salir():
    previo = st.session_state.pop("demo_sesion_anterior", None)
    if previo:
        st.session_state["sesion_activa"] = previo
    else:
        st.session_state.pop("sesion_activa", None)
    for clave in ("demo_sesion", "demo_etapa", "demo_presentacion", "demo_cursor", "demo_pista",
                  "demo_enfocar_pruebas_vista", "demo_enfocar_evidencias_vista"):
        st.session_state.pop(clave, None)
    st.switch_page("overview.py")


def recorrido_demostracion(ruta):
    sid = sesion_demo()
    if not sid:
        return
    st.session_state["sesion_activa"] = sid
    cursor = st.session_state.get("demo_cursor")
    if ruta != "monitor" and cursor and cursor.inicio is not None:
        st.session_state["demo_cursor"] = cursor.pausar(monotonic())

    etapa = etapa_demo()
    if RECORRIDO[etapa][2] != ruta:
        llegada = next((i for i, paso in enumerate(RECORRIDO) if paso[2] == ruta), None)
        if llegada is not None:
            etapa = st.session_state["demo_etapa"] = llegada
            _enfocar(ruta, RECORRIDO[llegada][3])

    # El encabezado toma este mismo texto para la pantalla. En papel queda al inicio del contenido.
    st.html('<p class="soc-demo-procedencia">Simulación · datos ficticios · sin captura real</p>')
    with st.container(key="demo_recorrido"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            chips([(f"Sesión {sid[:8]}", "neutral")])
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
                if st.toggle("Modo presentación", key="demo_presentacion", help="Amplía el contenido al compartir pantalla."):
                    st.html('<span class="soc-presentacion" aria-hidden="true"></span>')
                if st.button("Salir", key="demo_salir", type="tertiary", help="Salir de la demostración y volver al Dashboard."):
                    _salir()

        with st.container(key="demo_etapas"):
            pasos, acciones = st.columns([5, 3], vertical_alignment="center", gap="small")
            nuevo = pasos.selectbox("Recorrido de la demostración", range(len(RECORRIDO)), index=etapa,
                                    format_func=lambda i: f"{i + 1} de {len(RECORRIDO)} · {RECORRIDO[i][0]}",
                                    key=f"demo_paso_elegido_{etapa}", label_visibility="collapsed")
            if nuevo != etapa:
                _ir(nuevo, ruta)
            pasos.html(f'<p class="soc-demo-etapa-completa" aria-hidden="true">{escape(RECORRIDO[etapa][0])}</p>')
            with acciones, st.container(key="demo_botonera", horizontal=True, horizontal_alignment="right", gap="small"):
                if st.button("Anterior", key="demo_anterior", icon=":material/arrow_back:", width="content", disabled=etapa == 0):
                    _ir(etapa - 1, ruta)
                if st.button("Siguiente", key="demo_siguiente", icon=":material/arrow_forward:", width="content",
                             disabled=etapa == len(RECORRIDO) - 1):
                    _ir(etapa + 1, ruta)
