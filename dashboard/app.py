"""Entrada Streamlit. Conserva el comando: streamlit run dashboard/app.py."""
import sys
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.theme import selector_apariencia
from dashboard.demo_ui import recorrido_demostracion, sesion_demo
from dashboard.ui import icono

assets = Path(__file__).with_name("assets")
st.set_page_config(page_title="IoT Security Center | v2.0 RC", layout="wide", page_icon=str(assets / "mark.svg"))
st.logo(str(assets / "wordmark.svg"), icon_image=str(assets / "mark.svg"), size="large")
if st.session_state.get("sesion_activa"):
    from evaluation.store import Store
    import sqlite3
    try:
        sesion_activa = Store().get(st.session_state["sesion_activa"])
        with st.sidebar.container(key="sesion_lateral"):
            st.caption("Sesión activa")
            st.html(f'<strong class="soc-side-session">{escape(sesion_activa["entorno"])}</strong>')
            modalidad = "Sintética" if sesion_activa["modalidad"] == "sintetica" else "Campo"
            st.caption(f"{modalidad} · {sesion_activa['estado'].capitalize()} · {sesion_activa['id'][:8]}")
    except (ValueError, OSError, sqlite3.Error):
        st.sidebar.caption("La sesión activa no está accesible. Selecciona otra en Sesiones.")
else:
    with st.sidebar.container(key="sesion_lateral"):
        st.caption("Sesión activa")
        st.html('<strong class="soc-side-session">Sin sesión seleccionada</strong>')
pagina = st.navigation({
    "Consola": [
        st.Page("overview.py", title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/4_Monitor_en_vivo.py", title="Monitor en vivo", url_path="monitor", icon=":material/monitoring:"),
        st.Page("session_inventory.py", title="Inventario IoT", icon=":material/devices:"),
    ],
    "Evaluación": [
        st.Page("sessions.py", title="Sesiones de evaluación", icon=":material/folder_open:"),
        st.Page("security_tests.py", title="Pruebas de seguridad", icon=":material/fact_check:"),
        st.Page("evidence.py", title="Evidencias y métricas", icon=":material/description:"),
    ],
    "Sistema": [
        st.Page("settings.py", title="Configuración", icon=":material/settings:"),
    ],
    "Compatibilidad": [
        st.Page("pages/1_Simulacion_IA.py", title="Simulación sintética anterior", visibility="hidden"),
        st.Page("pages/2_Pruebas_de_campo.py", title="Campo anterior", visibility="hidden"),
        st.Page("pages/3_Inventario_IoT.py", title="Inventario anterior", visibility="hidden"),
        st.Page("pages/5_Correlacion_IDS.py", title="Correlación de archivos", visibility="hidden"),
    ],
})
# La apariencia pertenece a la interfaz compartida, antes de ejecutar el módulo activo.
selector_apariencia(icono)
st.sidebar.caption("La evidencia disponible no acredita el estado de funcionamiento de los sensores.")
if not sesion_demo():
    from dashboard.capture import estado_sidebar
    estado_sidebar()
recorrido_demostracion(pagina.url_path)
pagina.run()
