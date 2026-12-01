"""Entrada Streamlit. Conserva el comando: streamlit run dashboard/app.py."""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="IoT Security Center | v2.0 RC", layout="wide")
st.sidebar.markdown("**IoT Security Center**")
st.sidebar.caption("v2.0 RC · Monitoreo defensivo IoT · ITLA")
if st.session_state.get("sesion_activa"):
    from evaluation.store import Store
    import sqlite3
    try:
        sesion_activa = Store().get(st.session_state["sesion_activa"])
        st.sidebar.write(sesion_activa["entorno"])
        st.sidebar.caption(("Sintética" if sesion_activa["modalidad"] == "sintetica" else "Campo autorizado") + " · " + sesion_activa["estado"])
        st.sidebar.caption("ID " + sesion_activa["id"])
    except (ValueError, OSError, sqlite3.Error):
        st.sidebar.caption("La sesión activa no está accesible. Selecciona otra en Sesiones.")
pagina = st.navigation({
    "Monitoreo": [
        st.Page("overview.py", title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/4_Monitor_en_vivo.py", title="Monitor en vivo", url_path="monitor", icon=":material/monitoring:"),
        st.Page("session_inventory.py", title="Inventario IoT", icon=":material/devices:"),
    ],
    "Validación y análisis": [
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
st.sidebar.divider()
st.sidebar.caption("La evidencia disponible no acredita el estado de funcionamiento de los sensores.")
pagina.run()
