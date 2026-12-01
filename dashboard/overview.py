import os
import sys
import tempfile
from datetime import timedelta, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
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
from dashboard.pruebas_locales import listar_pruebas, verificar_prueba
from dashboard.ui import (iniciar_pagina, contexto, indicadores, tabla_datos, vacio,
                          actividad_temporal, estilo_grafico, sensores, AZUL, COLORES, SEVERIDADES)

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


def barras(datos, eje, colores=None):
    """Gráfico de barras horizontales con el valor al final."""
    figura = px.bar(
        datos, x="Cantidad", y=eje, orientation="h", text="Cantidad",
        color=eje if colores else None, color_discrete_map=colores
    )
    if not colores:
        figura.update_traces(marker_color=AZUL)
    figura.update_traces(
        textposition="outside", cliponaxis=False, marker_cornerradius=4
    )
    figura.update_layout(
        height=90 + 46 * len(datos), showlegend=False, bargap=0.35,
        margin=dict(l=0, r=50, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False),
        yaxis=dict(title=None, autorange="reversed")
    )
    return estilo_grafico(figura)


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

iniciar_pagina("Dashboard", "Visibilidad de eventos, hallazgos y evidencia de seguridad de la red IoT.", "Centro de monitoreo")
from dashboard.navigation import flujo_guiado
flujo_guiado()

st.sidebar.header("Origen de los datos")

opcion = st.sidebar.radio(
    "Selecciona:",
    ["Datos de ejemplo", "Sesión de evaluación", "Ruta de un log", "Subir archivos" , "Pruebas almacenadas"],
    key="dashboard_source",
)

sesion_central = None
if opcion == "Sesión de evaluación":
    from dashboard.workspace import abrir_almacen
    from evaluation.service import eventos_sesion, metricas
    almacen = abrir_almacen()
    if almacen is None:
        st.stop()
    sesiones = almacen.list()
    if not sesiones:
        vacio("Sin sesiones guardadas", "Crea una sesión y ejecuta un plan o vincula logs desde Inventario IoT.")
        from dashboard.navigation import opciones_sesion
        opciones_sesion("dashboard_sin_sesion")
        st.stop()
    ids_disponibles = [s["id"] for s in sesiones]
    activa = st.session_state.get("sesion_activa")
    sid = st.sidebar.selectbox("Sesión", ids_disponibles, index=ids_disponibles.index(activa) if activa in ids_disponibles else 0,
        format_func=lambda v: next(f"{s['entorno']} · {s['modalidad']} · {v[:8]}" for s in sesiones if s["id"] == v))
    sesion_central = almacen.get(sid)
    st.session_state["sesion_activa"] = sid

procedencia = ({"real": "Registros reales", "sintetica": "Registros sintéticos", "sin_verificar": "Sin verificar"}[sesion_central["procedencia"]]
              if sesion_central else "Registros sintéticos" if opcion == "Datos de ejemplo" else st.sidebar.selectbox(
    "Procedencia de los registros",
    ["Sin verificar", "Registros reales", "Registros sintéticos"],
    help="La integridad SHA-256 no acredita la procedencia. Confirma el origen de tus archivos.",
))
reales = procedencia == "Registros reales"
modo = "Sintéticos" if procedencia == "Registros sintéticos" else "Históricos"
contexto(modo, "Muestras de demostración; no representan una captura real." if opcion == "Datos de ejemplo"
         else f"{opcion} · Procedencia: {procedencia.lower()} · No es un flujo en vivo.")
events, errores = [], []

try:
    if sesion_central:
        with st.expander("Métricas de la sesión seleccionada"):
            st.json(metricas(sesion_central))
        if not sesion_central["ids"]:
            vacio("La sesión aún no tiene logs", "Los resultados disponibles pueden consultarse en Evidencias y métricas; vincula IDS para visualizar eventos.")
            st.stop()
        events, errores = eventos_sesion(almacen, sesion_central)
    elif opcion == "Datos de ejemplo":
        st.sidebar.caption("Datos ficticios incluidos en el proyecto.")
        with st.spinner("Leyendo muestras de demostración..."):
            events, errores = process(*MUESTRA)

    elif opcion == "Ruta de un log":
        ruta = st.sidebar.text_input(
            "Ruta del eve.json o log de Zeek",
            placeholder=r"C:\suricata-logs\eve.json"
        ).strip().strip('"')
        st.sidebar.button("Actualizar datos")
        if not ruta:
            st.info("Escribe la ruta del log en el panel izquierdo.")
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
            st.stop()

        prueba = st.sidebar.selectbox(
            "Seleccionar prueba",
            pruebas
        )

        st.sidebar.button("Actualizar pruebas")

        with st.spinner("Verificando integridad SHA-256..."):
            rutas = verificar_prueba(prueba)

        st.sidebar.success(
            "Integridad SHA-256 verificada."
        )

        st.sidebar.caption("Registros disponibles:")

        for archivo in rutas:
            st.sidebar.text(archivo.name)

        with st.spinner("Normalizando los registros verificados..."):
            events, errores = process(*rutas)



    else:
        archivos = st.sidebar.file_uploader(
            "Logs en formato JSON",
            type=["json", "log"],
            accept_multiple_files=True
        )
        if not archivos:
            st.info("Sube uno o varios logs desde el panel izquierdo.")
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
    st.warning("El archivo no contiene eventos reconocidos.")
    st.stop()

eventos = a_tabla(events)


# ==========================================
# 4. INDICADORES PRINCIPALES
# ==========================================

cuenta = eventos["Severidad"].value_counts()
indicadores([("Total de eventos", len(eventos), "Fuente completa · antes de filtros", AZUL)] + [
    (nivel, int(cuenta.get(nivel, 0)), "Severidad del evento", COLORES[nivel]) for nivel in SEVERIDADES
])

# ==========================================
# 5. FILTROS
# ==========================================

st.sidebar.divider()
st.sidebar.header("Filtros")

severidades = st.sidebar.multiselect(
    "Severidad",
    SEVERIDADES,
    default=["Alta", "Media", "Baja"]
)

categorias = st.sidebar.multiselect(
    "Categoría (vacío = todas)",
    sorted(eventos["Tipo"].unique())
)

visibles = eventos[eventos["Severidad"].isin(severidades)]

if categorias:
    visibles = visibles[visibles["Tipo"].isin(categorias)]

fuentes = st.sidebar.multiselect("Fuente (vacío = todas)", sorted(eventos["Fuente"].unique()))
if fuentes:
    visibles = visibles[visibles["Fuente"].isin(fuentes)]
busqueda = st.sidebar.text_input("Buscar IP, firma o protocolo", placeholder="Ej.: 192.168.1.10").strip()
if busqueda:
    mascara = visibles[["Origen", "Destino", "Firma", "Protocolo"]].astype(str).apply(
        lambda c: c.str.contains(busqueda, case=False, regex=False)).any(axis=1)
    visibles = visibles[mascara]
fechas_validas = eventos.loc[eventos["Fecha"] != "", "Fecha"]
if not fechas_validas.empty:
    rango = st.sidebar.date_input("Período (hora de República Dominicana)",
        value=(pd.Timestamp(fechas_validas.min()).date(), pd.Timestamp(fechas_validas.max()).date()))
    if isinstance(rango, (tuple, list)) and len(rango) == 2:
        dias = pd.to_datetime(visibles["Fecha"], errors="coerce").dt.date
        visibles = visibles[(dias >= rango[0]) & (dias <= rango[1])]
st.caption(f"{len(visibles):,} de {len(eventos):,} eventos visibles · Los gráficos y tablas respetan los filtros.")

resumen, detalle, analisis = st.tabs(
    ["Resumen", "Eventos", "Análisis con IA"]
)


# ==========================================
# 6. GRAFICOS Y TABLA
# ==========================================

with resumen:
    actividad_temporal([events[i] for i in visibles.index], reales=reales,
                       sinteticos=bool(sesion_central and sesion_central.get("demostracion")))
    if visibles.empty:
        vacio("Sin eventos en esta selección", "Amplía el período, incluye otra severidad o elimina la búsqueda.")
    else:
        izquierda, derecha = st.columns(2, gap="large")

        with izquierda:
            st.subheader("Por severidad")
            conteo = (
                visibles["Severidad"]
                .value_counts()
                .reindex(SEVERIDADES)
                .dropna()
                .astype(int)
                .rename_axis("Severidad")
                .reset_index(name="Cantidad")
            )
            st.plotly_chart(
                barras(conteo, "Severidad", COLORES),
                width="stretch"
            )

        with derecha:
            st.subheader("Por categoría")
            tipos = (
                visibles["Tipo"]
                .value_counts()
                .head(8)
                .rename_axis("Categoría")
                .reset_index(name="Cantidad")
            )
            st.plotly_chart(
                barras(tipos, "Categoría"),
                width="stretch"
            )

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

    tabla_datos(
        hallazgos,
        width="stretch",
        hide_index=True
    )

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

    modelo = st.text_input(
        "Modelo de Gemini (opcional)",
        value=os.getenv("GEMINI_MODEL", ""),
        placeholder="Vacío: usar el modelo configurado en el entorno",
    ).strip()

    st.caption(
        "Solo al solicitar el análisis se carga la configuración y se consulta Gemini. "
        "Se omiten las IP de origen y destino; revisa las firmas antes de compartir datos institucionales."
    )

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

    # La respuesta queda guardada y solo se muestra para su hallazgo.
    clave = f"{modelo}|{sorted(fila.to_dict().items())}"

    if st.button("Analizar y recomendar mitigación", type="primary"):
        try:
            from analizador_ia import analizar_evento
            st.session_state.pop("analisis", None)
            with st.spinner("Consultando la IA..."):
                respuesta = (analizar_evento(hallazgo, modelo or None) or "").strip()
            if not respuesta:
                st.error("La IA no devolvió texto. Inténtalo de nuevo.")
            elif respuesta.startswith("Error"):
                st.error(respuesta)
            else:
                st.session_state["analisis"] = (clave, respuesta)
        except Exception as error:
            st.error(f"No se pudo completar el análisis: {error}")

    guardado = st.session_state.get("analisis")

    if guardado and guardado[0] == clave:
        st.subheader("Análisis y recomendaciones")
        st.info(
            "Respuesta generada por IA. "
            "Verifícala antes de aplicar cambios."
        )
        from dashboard.ui import mostrar_recomendaciones
        mostrar_recomendaciones(guardado[1])


with analisis:
    st.write(
        "Los eventos relevantes se agrupan en hallazgos. "
        "Selecciona uno para que la IA lo analice y recomiende cómo mitigarlo."
    )
    mostrar_analisis(relevantes)


# ==========================================
# 8. PIE DE PAGINA
# ==========================================

st.divider()

st.caption(
    "Sistema de monitoreo IoT - Fechas en hora de República Dominicana. "
    "Las recomendaciones requieren revisión humana."
)
