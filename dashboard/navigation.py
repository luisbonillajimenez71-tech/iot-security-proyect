"""Navegación guiada compartida, sin cambiar de sesión implícitamente."""
import streamlit as st

from dashboard.demo_ui import sesion_demo
from dashboard.ui import contexto, panel_acciones

PASOS = [
    ("Preparar evaluación", "sessions.py"),
    ("Monitorear e identificar dispositivos", "session_inventory.py"),
    ("Realizar pruebas de seguridad", "security_tests.py"),
    ("Consultar y exportar resultados", "evidence.py"),
]


def siguiente_paso(s):
    if not s:
        return 0
    if s.get("estado") == "ejecutando":
        return 1
    if s.get("runs"):
        return 3
    if s.get("inventario") or s.get("plan"):
        return 2
    return 1


def navegar(pagina):
    st.switch_page(pagina)


def acciones_rapidas():
    """Atajos nativos: solo navegan, nunca capturan ni ejecutan pruebas."""
    destinos = [("Monitorear", "pages/4_Monitor_en_vivo.py", "monitoring"),
                ("Explorar inventario", "session_inventory.py", "devices"),
                ("Preparar pruebas", "security_tests.py", "fact_check"),
                ("Ver evidencias", "evidence.py", "folder_open")]
    panel_acciones(destinos, prefijo="atajo")


def contexto_sesion(s, *, pagina_actual=None):
    etiqueta = "Demostración sintética" if s.get("demostracion") else "Sintética" if s["modalidad"] == "sintetica" else "Sesión de campo"
    estados = {"borrador": "En preparación", "lista": "Lista para ejecutar", "ejecutando": "En ejecución", "completada": "Completada"}
    paso = PASOS[siguiente_paso(s)]
    with st.container(key="contexto_sesion", horizontal=True, horizontal_alignment="distribute",
                      vertical_alignment="center", gap="small"):
        contexto(etiqueta, f"{s['entorno']} · {estados.get(s['estado'], s['estado'])} · ID {s['id']}")
        if not sesion_demo() and paso[1] != pagina_actual and st.button("Siguiente paso: " + paso[0], key="siguiente_sesion",
                                                icon=":material/arrow_forward:", type="tertiary"):
            navegar(paso[1])


def opciones_sesion(prefijo="vacio"):
    cols = st.columns(2)
    if cols[0].button("Crear una sesión", key=f"{prefijo}_crear", width="stretch"):
        navegar("sessions.py")
    if cols[1].button("Seleccionar sesión existente", key=f"{prefijo}_seleccionar", width="stretch"):
        navegar("sessions.py")


def flujo_guiado():
    sid = st.session_state.get("sesion_activa")
    activa = None
    if sid:
        from dashboard.workspace import abrir_almacen
        store = abrir_almacen()
        if store:
            try:
                activa = store.get(sid)
                contexto_sesion(activa)
            except ValueError:
                st.info("La sesión seleccionada ya no está disponible. Selecciona otra sesión.")
    with st.expander("Etapas de evaluación"):
        for i, (titulo, pagina) in enumerate(PASOS):
            if st.button(f"{i + 1}. {titulo}", key=f"guia_{i}", type="tertiary"):
                navegar(pagina)
        st.page_link("pages/4_Monitor_en_vivo.py", label="Abrir monitor de tráfico", icon=":material/monitoring:")
