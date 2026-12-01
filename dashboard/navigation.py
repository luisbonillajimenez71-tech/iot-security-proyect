"""Navegación guiada compartida, sin cambiar de sesión implícitamente."""
import streamlit as st

from dashboard.ui import contexto

PASOS = [
    ("Preparar evaluación", "sessions.py"),
    ("Monitorear e identificar dispositivos", "session_inventory.py"),
    ("Realizar pruebas de seguridad", "security_tests.py"),
    ("Consultar y exportar resultados", "evidence.py"),
]


def siguiente_paso(s):
    if not s:
        return 0
    if s.get("runs"):
        return 3
    if s.get("inventario") or s.get("plan"):
        return 2
    return 1


def navegar(pagina):
    st.switch_page(pagina)


def contexto_sesion(s):
    etiqueta = "Demostración sintética" if s.get("demostracion") else "Sintética" if s["modalidad"] == "sintetica" else "Campo autorizado"
    contexto(etiqueta, f"{s['entorno']} · {s['estado']} · ID {s['id']}")


def opciones_sesion(prefijo="vacio"):
    cols = st.columns(2)
    if cols[0].button("Crear una sesión", key=f"{prefijo}_crear", width="stretch"):
        navegar("sessions.py")
    if cols[1].button("Seleccionar sesión existente", key=f"{prefijo}_seleccionar", width="stretch"):
        navegar("sessions.py")


def flujo_guiado():
    st.subheader("Flujo de evaluación")
    st.caption("Una sesión conecta inventario, pruebas, resultados y evidencias. Los pasos no ejecutan verificaciones al navegar.")
    if st.button("Crear demostración offline", type="primary", key="crear_demo_dashboard"):
        from dashboard.workspace import abrir_almacen, accion
        from evaluation.demo import crear_demostracion
        store = abrir_almacen()
        if store:
            s = accion(crear_demostracion, store)
            if s:
                st.session_state["sesion_activa"] = s["id"]
                st.session_state["dashboard_source"] = "Sesión de evaluación"
                st.rerun()
    st.caption("Creación explícita de una sesión nueva con datos ficticios, ejecución local y recomendaciones predefinidas. Sin red, Gemini ni sensores.")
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
    st.info("Siguiente paso recomendado: " + PASOS[siguiente_paso(activa)][0])
    cols = st.columns(2)
    for i, (titulo, pagina) in enumerate(PASOS):
        if cols[i % 2].button(f"{i + 1}. {titulo}", key=f"guia_{i}", width="stretch"):
            navegar(pagina)
    st.page_link("pages/4_Monitor_en_vivo.py", label="Abrir monitor de tráfico")
