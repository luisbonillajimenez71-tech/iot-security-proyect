import os
import sys
import tempfile
import hashlib
import json
from datetime import timedelta, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

# ==========================================
# 0. RUTA DEL PROYECTO
# ==========================================

# Permite encontrar los módulos que están
# en la carpeta principal del proyecto.

CARPETA_PROYECTO = Path(__file__).resolve().parent.parent

if str(CARPETA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(CARPETA_PROYECTO))

from core import process
from dashboard.capture import estado_breve
from dashboard.demo_ui import acceso_demostracion, sesion_demo
from dashboard.filters import Filtros
from dashboard.ia import analisis_de_sesion, consultar, seleccionar_analisis
from dashboard.navigation import acciones_rapidas, flujo_guiado, opciones_sesion
from dashboard.pruebas_locales import listar_pruebas, verificar_prueba
from evaluation.privacy import guardar_analisis, nombre_analisis, sanitizar
from dashboard.ui import (iniciar_pagina, chips, indicadores, tabla_datos, vacio,
                          actividad_temporal, sensores, AZUL, COLORES, SEVERIDADES,
                          grafico_dona, grafico_ranking, seccion, panorama_dashboard, superficie)

HORA_RD = timezone(timedelta(hours=-4))
COLUMNAS = [
    "Fecha", "Origen", "Destino", "Puerto", "Protocolo",
    "Tipo", "Severidad", "Fuente", "Firma",
]
MUESTRA = [
    CARPETA_PROYECTO / "data" / "demo" / "eve.json",
    CARPETA_PROYECTO / "data" / "demo" / "zeek_conn.json",
]


def a_tabla(events):
    """Convierte los eventos del motor a las columnas del panel."""
    filas = []
    for e in events:
        fecha = ""
        if e["timestamp"]:
            fecha = (
                pd.Timestamp(e["timestamp"])
                .tz_convert(HORA_RD)
                .strftime("%Y-%m-%d %H:%M:%S")
            )
        filas.append({
            "Fecha": fecha,
            "Origen": e["src_ip"] or "-",
            "Destino": e["dst_ip"] or "-",
            "Puerto": e["dst_port"],
            "Protocolo": e["protocol"] or "-",
            "Tipo": e["category"],
            "Severidad": e["severity"].capitalize(),
            "Fuente": e["source"],
            "Firma": e["signature"] or "",
        })
    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    tabla["Puerto"] = tabla["Puerto"].astype("Int64")
    return tabla


def agrupar_hallazgos(tabla):
    """Une los eventos repetidos de un mismo origen, destino y clasificación."""
    claves = ["Severidad", "Tipo", "Firma", "Origen", "Destino"]
    hallazgos = []
    for valores, grupo in tabla.groupby(claves, sort=False):
        puertos = sorted(int(p) for p in grupo["Puerto"].dropna().unique())
        hallazgos.append({
            **dict(zip(claves, valores)),
            "Cantidad": len(grupo),
            "Puertos": ", ".join(map(str, puertos[:30]))
            + (" ..." if len(puertos) > 30 else ""),
            "Protocolos": ", ".join(sorted(grupo["Protocolo"].unique())),
            "Primera": grupo["Fecha"].min(),
            "Última": grupo["Fecha"].max(),
        })
    hallazgos.sort(
        key=lambda h: (SEVERIDADES.index(h["Severidad"]), -h["Cantidad"])
    )
    return pd.DataFrame(hallazgos)


def procesar_subidos(archivos):
    """Guarda los archivos subidos en una carpeta temporal y los procesa."""
    with tempfile.TemporaryDirectory() as carpeta:
        rutas = []
        for numero, archivo in enumerate(archivos):
            ruta = Path(carpeta) / f"{numero}.json"
            ruta.write_bytes(archivo.getvalue())
            rutas.append(ruta)
        with st.spinner("Normalizando los registros verificados..."):
            events, errores = process(*rutas)
        for numero, archivo in enumerate(archivos):
            errores = [
                e.replace(str(rutas[numero]), archivo.name) for e in errores
            ]
    return events, errores


# ==========================================
# 1. CONFIGURACION DE LA PAGINA
# ==========================================

def resumen_evaluacion(sesion, metricas):
    """Contexto de la sesión completa, independiente de los filtros de eventos."""
    seccion("Evaluación seleccionada", f"{sesion['entorno']} · {sesion['id'][:8]}", icon="archivo")
    estado = sesion["estado"].replace("_", " ").capitalize()
    modo = "Simulación sintética" if sesion["modalidad"] == "sintetica" else "Evaluación de campo"
    ejecuciones = metricas["ejecuciones"]
    etiqueta_ejecuciones = "1 ejecución" if ejecuciones == 1 else f"{ejecuciones} ejecuciones"
    etiquetas = [(modo, "warning" if sesion["modalidad"] == "sintetica" else "info"), (estado, "neutral"),
                 (etiqueta_ejecuciones, "neutral")]
    if sesion["runs"]:
        if sesion["modalidad"] == "sintetica":
            casos = sesion["runs"][-1].get("resultados", [])
            etiquetas.append((f"{len(casos)} casos en la última ejecución", "neutral"))
        else:
            validas = metricas.get("muestras_disponibilidad")
            if validas:
                etiquetas.append((f"{metricas['con_respuesta']} de {validas} comprobaciones válidas respondieron", "neutral"))
    chips(etiquetas)
    with st.expander("Métricas de la sesión seleccionada"):
        st.json(metricas)


demo = sesion_demo()
cabecera, acceso_gemini = st.columns([1.3, 1] if demo else [2.4, 1], vertical_alignment="center")
with cabecera:
    iniciar_pagina("Dashboard", "Actividad de red, severidad y hallazgos de la evaluación.")
acceso_demostracion()
estado_fuente = st.empty()
if demo:
    with acceso_gemini, st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
        boton_gemini = st.container(width="content")
        opciones_fuente = st.popover("Filtros de la demostración", icon=":material/tune:")
else:
    boton_gemini = acceso_gemini.container(horizontal=True, horizontal_alignment="right")
    opciones_fuente = st.expander("Fuente y filtros", icon=":material/tune:")
with opciones_fuente:
    fuente_form, filtros_form = (st.container(), st.container()) if demo else st.columns([1, 2], gap="medium")
    fuente_form.markdown("**Origen de los datos**")

origenes = ["Datos de ejemplo", "Sesión de evaluación", "Ruta de un log", "Subir archivos", "Pruebas almacenadas"]
selector_fuente = Filtros("dashboard")
opcion = "Sesión de evaluación" if demo else fuente_form.radio("Selecciona:", origenes,
    index=selector_fuente.indice("source", origenes), **selector_fuente.widget("source"))

sesion_central = None
if opcion == "Sesión de evaluación":
    from dashboard.workspace import abrir_almacen
    from evaluation.service import eventos_sesion, metricas
    almacen = abrir_almacen()
    if almacen is None:
        st.stop()
    sesiones = [s for s in almacen.list() if not demo or s["id"] == demo]
    if not sesiones:
        with estado_fuente.container():
            panorama_dashboard("Sin verificar", None, None, fuente=opcion, sesion="Sin sesión disponible",
                               sensor=None if demo else estado_breve())
        vacio("Sin sesiones guardadas", "Crea una sesión y ejecuta un plan o vincula logs desde Inventario IoT.")
        opciones_sesion("dashboard_sin_sesion")
        flujo_guiado()
        st.stop()
    ids_disponibles = [s["id"] for s in sesiones]
    activa = st.session_state.get("sesion_activa")
    if demo:
        fuente_form.caption("Registros sintéticos guardados en esta demostración.")
        sid = demo
    else:
        sid = fuente_form.selectbox("Sesión", ids_disponibles, index=ids_disponibles.index(activa) if activa in ids_disponibles else 0,
            format_func=lambda v: next(f"{s['entorno']} · {s['modalidad']} · {v[:8]}" for s in sesiones if s["id"] == v))
    sesion_central = almacen.get(sid)
    st.session_state["sesion_activa"] = sid

procedencia = ({"real": "Registros reales", "sintetica": "Registros sintéticos", "sin_verificar": "Sin verificar"}[sesion_central["procedencia"]]
              if sesion_central else "Registros sintéticos" if opcion == "Datos de ejemplo" else fuente_form.selectbox(
    "Procedencia de los registros",
    ["Sin verificar", "Registros reales", "Registros sintéticos"],
    help="La integridad SHA-256 no acredita la procedencia. Confirma el origen de tus archivos.",
))
reales = procedencia == "Registros reales"
sensor = None if demo else estado_breve()
sesion_label = f"{sesion_central['entorno']} · {sesion_central['id'][:8]}" if sesion_central else "Sin sesión como fuente"


def mostrar_contexto(total=None, visibles=None, ultima=None):
    with estado_fuente.container():
        panorama_dashboard(procedencia, total, visibles, ultima, fuente=opcion, sesion=sesion_label, sensor=sensor)


mostrar_contexto()
franja_kpi = st.empty()
events, errores = [], []

try:
    if sesion_central:
        if not sesion_central["ids"]:
            mostrar_contexto(0, 0)
            vacio("La sesión aún no tiene logs", "Los resultados disponibles pueden consultarse en Evidencias y métricas; vincula IDS para visualizar eventos.")
            with st.container(key="dashboard_evaluacion"):
                resumen_evaluacion(sesion_central, metricas(sesion_central))
            acciones_rapidas()
            st.stop()
        events, errores = eventos_sesion(almacen, sesion_central)
    elif opcion == "Datos de ejemplo":
        fuente_form.caption("Datos ficticios incluidos en el proyecto.")
        with st.spinner("Leyendo muestras de demostración..."):
            events, errores = process(*MUESTRA)

    elif opcion == "Ruta de un log":
        ruta = fuente_form.text_input(
            "Ruta del eve.json o log de Zeek",
            placeholder=r"C:\suricata-logs\eve.json"
        ).strip().strip('"')
        fuente_form.button("Actualizar datos")
        if not ruta:
            st.info("Escribe la ruta del log en Fuente y filtros.")
            acciones_rapidas()
            st.stop()
        if not Path(ruta).is_file():
            st.error("No se encontró el archivo indicado.")
            st.stop()
        with st.spinner("Procesando el archivo seleccionado..."):
            events, errores = process(ruta)

    elif opcion == "Pruebas almacenadas":
        pruebas = listar_pruebas()

        if not pruebas:
            st.info(
                "No hay exportaciones con manifiesto de integridad."
            )
            acciones_rapidas()
            st.stop()

        prueba = fuente_form.selectbox(
            "Seleccionar prueba",
            pruebas
        )

        fuente_form.button("Actualizar pruebas")

        with st.spinner("Verificando integridad SHA-256..."):
            rutas = verificar_prueba(prueba)

        fuente_form.success(
            "Integridad SHA-256 verificada."
        )

        fuente_form.caption("Registros disponibles:")

        for archivo in rutas:
            fuente_form.text(archivo.name)

        with st.spinner("Normalizando los registros verificados..."):
            events, errores = process(*rutas)



    else:
        archivos = fuente_form.file_uploader(
            "Logs en formato JSON",
            type=["json", "log"],
            accept_multiple_files=True
        )
        if not archivos:
            st.info("Sube uno o varios logs desde Fuente y filtros.")
            acciones_rapidas()
            st.stop()
        with st.spinner("Procesando archivos cargados..."):
            events, errores = procesar_subidos(archivos)

except (OSError, ValueError, TypeError, AttributeError) as error:
    st.error(f"No se pudo procesar el log: {error}")
    st.stop()

if errores:
    with st.expander(f"Avisos de lectura ({len(errores)})"):
        for aviso in errores[:50]:
            st.text(aviso)

if not events:
    mostrar_contexto(0, 0)
    vacio("No hay eventos reconocidos", "Revisa el formato de la fuente o selecciona Datos de ejemplo en Fuente y filtros. No se generaron registros de relleno.")
    acciones_rapidas()
    st.stop()

eventos = a_tabla(events)


# ==========================================
# 4. INDICADORES PRINCIPALES
# ==========================================

# ==========================================
# 5. FILTROS
# ==========================================

filtros_form.markdown("**Selección de eventos**")
filtros = Filtros(f"dashboard_demo_{demo}" if demo else f"dashboard_datos_{sesion_central['id'] if sesion_central else opcion}")

severidades = filtros_form.multiselect(
    "Severidad",
    SEVERIDADES,
    default=filtros.valor("severidades", SEVERIDADES if demo else ["Alta", "Media", "Baja"]),
    **filtros.widget("severidades"),
)

categorias_opciones = sorted(eventos["Tipo"].unique())
categorias = filtros_form.multiselect(
    "Categoría (vacío = todas)",
    categorias_opciones, default=[c for c in filtros.valor("categorias", []) if c in categorias_opciones],
    **filtros.widget("categorias"),
)

visibles = eventos[eventos["Severidad"].isin(severidades)]

if categorias:
    visibles = visibles[visibles["Tipo"].isin(categorias)]

fuentes_opciones = sorted(eventos["Fuente"].unique())
fuentes = filtros_form.multiselect("Fuente (vacío = todas)", fuentes_opciones,
    default=[f for f in filtros.valor("fuentes", []) if f in fuentes_opciones], **filtros.widget("fuentes"))
if fuentes:
    visibles = visibles[visibles["Fuente"].isin(fuentes)]
busqueda = filtros_form.text_input("Buscar IP, firma o protocolo", value=filtros.valor("busqueda", ""),
    placeholder="Escribe una IP o un término", **filtros.widget("busqueda")).strip()
if busqueda:
    mascara = visibles[["Origen", "Destino", "Firma", "Protocolo"]].astype(str).apply(
        lambda c: c.str.contains(busqueda, case=False, regex=False)).any(axis=1)
    visibles = visibles[mascara]
fechas_validas = eventos.loc[eventos["Fecha"] != "", "Fecha"]
if not fechas_validas.empty:
    rango = filtros_form.date_input("Período (hora de República Dominicana)",
        value=filtros.valor("periodo", (pd.Timestamp(fechas_validas.min()).date(), pd.Timestamp(fechas_validas.max()).date())),
        **filtros.widget("periodo"))
    if isinstance(rango, (tuple, list)) and len(rango) == 2:
        dias = pd.to_datetime(visibles["Fecha"], errors="coerce").dt.date
        visibles = visibles[(dias >= rango[0]) & (dias <= rango[1])]
ultima = visibles.loc[visibles["Fecha"] != "", "Fecha"].max() if not visibles.empty else None
mostrar_contexto(len(eventos), len(visibles), ultima)
cuenta = visibles["Severidad"].value_counts()
direcciones = pd.concat([visibles["Origen"], visibles["Destino"]])
with franja_kpi.container():
    indicadores([("Eventos seleccionados", len(visibles), f"De {len(eventos)} registros de la fuente", AZUL),
                 ("Prioridad alta", int(cuenta.get("Alta", 0)), "Eventos de severidad alta", COLORES["Alta"]),
                 ("Direcciones observadas", int(direcciones[direcciones != "-"].nunique()), "IP únicas de origen o destino", AZUL),
                 ("Protocolos", int(visibles.loc[visibles["Protocolo"] != "-", "Protocolo"].nunique()), "En los registros filtrados", AZUL)])

with boton_gemini:
    if st.button("Abrir análisis con Gemini", icon=":material/auto_awesome:"):
        st.session_state["dashboard_vista"] = "Análisis con IA"
resumen, detalle, analisis = st.tabs(["Resumen", "Eventos", "Análisis con IA"], key="dashboard_vista", on_change="rerun")


# ==========================================
# 6. GRAFICOS Y TABLA
# ==========================================

with resumen:
    if visibles.empty:
        vacio("Sin eventos en esta selección", "Amplía el período, incluye otra severidad o elimina la búsqueda.")
    else:
        with superficie("dashboard_graficos"):
            en_tiempo, severidad = st.columns([1.65, 1], gap="medium")
            with en_tiempo:
                actividad_temporal([events[i] for i in visibles.index], reales=reales,
                                   sinteticos=procedencia == "Registros sintéticos", compacto=True)
            with severidad:
                seccion("Distribución de severidad", "Sobre los eventos de esta selección.", icon="escudo")
                grafico_dona(cuenta.reindex(SEVERIDADES).dropna(), clave="dashboard_severidad", compacto=True)
        actividad_col, resumen_col = st.columns([1.8, 1], gap="medium")
        with actividad_col:
            with st.container(key="dashboard_actividad"):
                seccion("Actividad reciente", "Hasta 20 hallazgos de la selección.", icon="actividad")
                recientes = visibles[visibles["Severidad"] != "Info"].sort_values("Fecha", ascending=False, kind="stable").head(20)
                if recientes.empty:
                    vacio("Sin hallazgos en esta selección", "Los registros informativos están disponibles en Eventos.")
                else:
                    actividad = recientes.assign(Actividad=recientes["Firma"].where(recientes["Firma"] != "", recientes["Tipo"]))
                    tabla_datos(actividad[["Fecha", "Severidad", "Actividad", "Origen", "Destino"]], height=245)
                    st.caption("Las alertas requieren revisión. Una alerta no confirma una vulnerabilidad.")
            with st.expander("Categorías de hallazgos"):
                categorias_eventos = visibles.loc[visibles["Severidad"] != "Info", "Tipo"].value_counts()
                grafico_ranking(categorias_eventos, clave="dashboard_categorias", limite=8)
        with resumen_col:
            with st.container(key="dashboard_distribucion_protocolos"):
                seccion("Protocolos observados", icon="red")
                grafico_dona(visibles["Protocolo"].replace("-", "Sin identificar").value_counts(),
                             clave="dashboard_protocolos", compacto=True)
            if sesion_central:
                with st.container(key="dashboard_evaluacion"):
                    resumen_evaluacion(sesion_central, metricas(sesion_central))
            else:
                st.caption("Selecciona una sesión en Fuente y filtros para consultar su evaluación.")
        with st.expander("Explorar direcciones y comunicaciones"):
            izquierda, derecha = st.columns(2)
            with izquierda:
                st.subheader("Direcciones con mayor actividad")
                grafico_ranking(direcciones[direcciones != "-"].value_counts(), clave="dashboard_direcciones")
                st.caption("Apariciones como origen o destino; un evento puede incluir dos direcciones.")
            with derecha:
                st.subheader("Comunicaciones más frecuentes")
                pares = visibles[(visibles["Origen"] != "-") & (visibles["Destino"] != "-")]
                grafico_ranking((pares["Origen"] + " → " + pares["Destino"]).value_counts(), clave="dashboard_comunicaciones")
                st.caption("Pares origen → destino de la selección. No acredita autorización ni vulnerabilidad.")
        with st.expander("Categorías de todos los eventos seleccionados"):
            grafico_ranking(visibles["Tipo"].value_counts(), clave="dashboard_todas_categorias", limite=8)

    if not demo:
        with st.expander("Evidencia local de sensores · funcionamiento no verificado"):
            from simulator.monitor_vivo import REGISTRO
            from simulator.alertas_vivo import REGISTRO_IDS
            sensores([("Tcpdump", REGISTRO), ("Suricata", REGISTRO_IDS)])

with detalle:
    st.caption(f"{len(visibles)} eventos con los filtros actuales.")
    tabla_datos(
        visibles,
        width="stretch",
        hide_index=True,
        height=520
    )


# ==========================================
# 7. ANALISIS Y MITIGACION CON IA
# ==========================================

relevantes = visibles[visibles["Severidad"] != "Info"]


def mostrar_analisis(relevantes):
    if relevantes.empty:
        st.success("No hay eventos relevantes con los filtros actuales.")
        return

    hallazgos = agrupar_hallazgos(relevantes)

    indice = st.selectbox(
        "Hallazgo a analizar:",
        options=hallazgos.index,
        format_func=lambda i: (
            f"{hallazgos.loc[i, 'Severidad']} - "
            f"{hallazgos.loc[i, 'Firma'] or hallazgos.loc[i, 'Tipo']} - "
            f"{hallazgos.loc[i, 'Origen']} → {hallazgos.loc[i, 'Destino']} "
            f"({hallazgos.loc[i, 'Cantidad']} eventos)"
        )
    )

    st.caption("Gemini recibe solo un resumen sanitizado. Las IP, firmas y registros originales quedan fuera de la consulta.")
    accion_ia = st.container()
    with st.expander("Opciones avanzadas del análisis"):
        modelo = st.text_input(
            "Modelo de Gemini (opcional)",
            value=os.getenv("GEMINI_MODEL", ""),
            placeholder="Vacío: usar el modelo configurado en el entorno",
        ).strip()

    fila = hallazgos.loc[indice]

    # No se envían direcciones IP a un servicio externo.
    hallazgo = {
        "contexto": {"tipo_datos": "sinteticos" if procedencia == "Registros sintéticos" else "historicos" if reales else "sin_verificar",
                     "registros": "sinteticos" if procedencia == "Registros sintéticos" else "historicos" if reales else "sin_verificar",
                     "disponibilidad_servicios": "no_evaluada", "alertas_ids": "sinteticas" if procedencia == "Registros sintéticos" else "no_evaluadas"},
        "tipo": fila["Tipo"],
        "firma": fila["Firma"],
        "severidad": fila["Severidad"],
        "cantidad_de_eventos": int(fila["Cantidad"]),
        "puertos_de_destino": fila["Puertos"],
        "protocolos": fila["Protocolos"],
        "primera_vez": fila["Primera"],
        "ultima_vez": fila["Última"],
        "origen": "equipo de origen",
        "destino": "equipo de destino",
    }

    with st.expander("Ver el resumen sanitizado del hallazgo"):
        st.json(sanitizar(hallazgo))

    referencias = sorted(sesion_central["ids"]) if sesion_central else [opcion]
    # Huella local de los registros agrupados y la fuente. Nunca se envía a Gemini.
    clave = hashlib.sha256(json.dumps([referencias, fila.to_dict()], sort_keys=True, default=str).encode()).hexdigest()
    if sesion_central:
        sid = sesion_central["id"]
        ejecuciones = [r["id"] for r in sesion_central["runs"] if referencias and
                       sorted(r.get("fuentes_ids") or (r.get("correlacion") or {}).get("fuentes_ids", [])) == referencias]
        run = ejecuciones[0] if len(ejecuciones) == 1 else None
        nombre = nombre_analisis(run, clave)
        actual = almacen.get(sid)
        respuestas = [a for a in actual["artifacts"] if a["tipo"] == "analisis_ia" and a["nombre"] == nombre]
        nuevo = None
        boton = "Volver a consultar Gemini para este hallazgo" if respuestas else "Analizar hallazgo con Gemini"
        if accion_ia.button(boton, type="primary", key="ia_hallazgo_accion"):
            nuevo = consultar(guardar_analisis, almacen, sid, hallazgo, ejecucion=run, hallazgo=clave, modelo=modelo or None)
            if nuevo:
                respuestas.append(nuevo)
        seleccionar_analisis(almacen, sid, respuestas, clave=f"ia_hallazgo_{sid}_{clave}", nuevo=nuevo)
        with st.expander("Ver hallazgos agrupados"):
            tabla_datos(hallazgos)
        return

    st.caption("Para conservar el análisis al cerrar la aplicación, vincula la fuente a una sesión de evaluación.")
    guardados = st.session_state.setdefault("analisis_sin_sesion", {})
    boton = "Volver a consultar Gemini para este hallazgo" if clave in guardados else "Analizar hallazgo con Gemini"
    if accion_ia.button(boton, type="primary"):
        try:
            from analizador_ia import analizar_evento
            with st.spinner("Consultando Gemini…"):
                respuesta = (analizar_evento(hallazgo, modelo or None) or "").strip()
            if not respuesta:
                st.error("La IA no devolvió texto. Inténtalo de nuevo.")
            elif respuesta.startswith("Error"):
                st.error(respuesta)
            else:
                guardados[clave] = respuesta
        except (ValueError, OSError):
            st.error("No se pudo completar la consulta a Gemini.")

    if clave in guardados:
        chips([("Respuesta de Gemini · fuente sin sesión", "info")])
        from dashboard.ui import mostrar_recomendaciones
        mostrar_recomendaciones(guardados[clave])
    with st.expander("Ver hallazgos agrupados"):
        tabla_datos(hallazgos)


with analisis:
    if sesion_central:
        sesion_tab, hallazgo_tab = st.tabs(["Sesión completa", "Hallazgo individual"])
        with sesion_tab:
            analisis_de_sesion(almacen, sesion_central)
        with hallazgo_tab:
            mostrar_analisis(relevantes)
    else:
        mostrar_analisis(relevantes)

if sesion_central and visibles.empty:
    with st.container(key="dashboard_evaluacion"):
        resumen_evaluacion(sesion_central, metricas(sesion_central))
if not demo:
    acciones_rapidas()
    flujo_guiado()

# ==========================================
# 8. PIE DE PAGINA
# ==========================================

st.divider()

st.caption(
    "Sistema de monitoreo IoT - Fechas en hora de República Dominicana. "
    "Las recomendaciones requieren revisión humana."
)
