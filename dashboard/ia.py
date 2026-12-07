"""Controles explícitos de Gemini y lectura de análisis verificados."""
import sqlite3

import streamlit as st

from dashboard.ui import aviso, chips, mostrar_recomendaciones, seccion, vacio
from evaluation.gemini import ErrorGemini, comprobar_conectividad
from evaluation.privacy import analizar_sesion, leer_analisis, nombre_analisis, resumen_sesion
from evaluation.store import ahora


def consultar(func, *args, **kwargs):
    try:
        with st.spinner("Consultando Gemini…"):
            return func(*args, **kwargs)
    except (ErrorGemini, ValueError) as error:
        st.error(str(error))
    except (sqlite3.Error, OSError):
        st.error("No se pudo guardar el análisis. Revisa el acceso al almacén de la sesión.")
    return None


def mostrar_analisis_guardado(store, sid, artefacto):
    try:
        datos = leer_analisis(store, sid, artefacto)
    except (ValueError, TypeError, KeyError, sqlite3.Error, OSError):
        st.error("No se pudo verificar la integridad o el formato del análisis guardado.")
        return
    etiquetas = [("Respuesta de Gemini", "info"), ("Integridad SHA-256 verificada", "success")]
    if datos.get("modelo"):
        etiquetas.append((datos["modelo"], "neutral"))
    chips(etiquetas)
    detalle = [artefacto["creado_utc"][:19].replace("T", " ") + " UTC"]
    detalle.append("Ejecución " + datos["ejecucion"][:8] if datos["ejecucion"] else "Sin ejecución asociada")
    if datos.get("hallazgo"):
        detalle.append("Hallazgo " + datos["hallazgo"][:10])
    st.caption(" · ".join(detalle))
    mostrar_recomendaciones(datos["respuesta"])


def seleccionar_analisis(store, sid, artefactos, *, clave, nuevo=None):
    if not artefactos:
        return
    por_id = {a["id"]: a for a in reversed(artefactos)}
    if nuevo:
        st.session_state[clave] = nuevo["id"]
    elegido = st.selectbox("Respuesta guardada", por_id, key=clave, format_func=lambda aid: (
        f"{'Hallazgo' if por_id[aid]['nombre'].startswith('gemini-hallazgo-') else 'Sesión'} · "
        f"{por_id[aid]['creado_utc'][:19].replace('T', ' ')} UTC · {aid[:6]}"))
    mostrar_analisis_guardado(store, sid, por_id[elegido])


def analisis_de_sesion(store, s, *, historial=False, abrir_local=False):
    sid = s["id"]
    consulta_fallida = False
    runs = [r for r in reversed(s["runs"]) if r.get("resultados") and r.get("estado") != "ejecutando"]
    artefactos = [a for a in s["artifacts"] if a["tipo"] == "analisis_ia"]
    if runs and s["estado"] != "ejecutando":
        opciones = {r["id"]: r for r in runs}
        with st.container(key=f"gemini_{sid}"):
            seccion("Análisis de la sesión con Gemini", "Genera una interpretación de los resultados de una ejecución.", icon="analisis")
            seleccion, accion = st.columns([1.25, 1], vertical_alignment="bottom", gap="medium")
            ejecucion = seleccion.selectbox("Ejecución que quieres analizar", opciones, key=f"ia_run_{sid}",
                                           format_func=lambda r: f"{opciones[r].get('inicio_utc', '')[:16].replace('T', ' ')} UTC · {r[:8]}")
            nombre = nombre_analisis(ejecucion)
            respuestas = [a for a in artefactos if a["nombre"] == nombre]
            boton = "Volver a consultar Gemini para esta ejecución" if respuestas else "Analizar resumen sanitizado con Gemini"
            nuevo = None
            if accion.button(boton, type="primary", key=f"ia_consulta_{sid}", icon=":material/auto_awesome:", width="stretch"):
                nuevo = consultar(analizar_sesion, store, sid, ejecucion)
                consulta_fallida = nuevo is None
                if nuevo:
                    respuestas.append(nuevo)
                    artefactos.append(nuevo)
            st.caption("Gemini recibe métricas agregadas. Los nombres, IP, firmas, registros originales y credenciales quedan fuera del contenido enviado.")
            with st.expander("Ver el resumen sanitizado que se envía a Gemini"):
                st.json(resumen_sesion(s, ejecucion))
        seleccionar_analisis(store, sid, respuestas, clave=f"ia_respuesta_{sid}_{ejecucion}", nuevo=nuevo)
    else:
        seccion("Análisis de la sesión con Gemini", icon="analisis")
        vacio("Análisis pendiente", "Selecciona una sesión con resultados de una ejecución terminada.")

    if s.get("recomendaciones_offline"):
        with st.expander("Consultar recomendaciones locales predefinidas", expanded=abrir_local or consulta_fallida):
            mostrar_recomendaciones(s["recomendaciones_offline"], offline=True)
    if historial:
        with st.expander("Historial de análisis de la sesión"):
            if artefactos:
                seleccionar_analisis(store, sid, artefactos, clave=f"ia_historial_{sid}")
            else:
                vacio("Sin análisis guardados", "Las consultas de sesión y hallazgo aparecerán aquí con su evidencia verificable.")


def diagnostico_gemini():
    seccion("Conectividad con Gemini", "Envía una consulta ficticia con el modelo configurado. Puede consumir cuota.", icon="red")
    if st.button("Comprobar conexión con Gemini", type="primary"):
        try:
            with st.spinner("Comprobando Gemini…"):
                modelo = comprobar_conectividad()
            resultado = (True, f"El modelo {modelo} respondió a la consulta ficticia.", ahora())
        except ErrorGemini as error:
            resultado = (False, str(error), ahora())
        st.session_state["diagnostico_gemini"] = resultado
    resultado = st.session_state.get("diagnostico_gemini")
    if resultado:
        confirmado, detalle, fecha = resultado
        aviso("Conexión comprobada" if confirmado else "La comprobación no completó la consulta",
              f"{detalle} · {fecha[:19].replace('T', ' ')} UTC", tono="success" if confirmado else "warning")
