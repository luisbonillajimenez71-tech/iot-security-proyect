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

HORA_RD = timezone(timedelta(hours=-4))
SEVERIDADES = ["Alta", "Media", "Baja", "Info"]
# Colores de estado: siempre acompañados del nombre de la severidad.
COLORES = {
    "Alta": "#d03b3b", "Media": "#ec835a",
    "Baja": "#fab219", "Info": "#898781",
}
ICONOS = {"Alta": "🔴", "Media": "🟠", "Baja": "🟡", "Info": "⚪"}
AZUL = "#3987e5"
COLUMNAS = [
    "Fecha", "Origen", "Destino", "Puerto", "Protocolo",
    "Tipo", "Severidad", "Fuente", "Firma",
]
MUESTRA = [
    CARPETA_PROYECTO / "data" / "sample" / "eve.json",
    CARPETA_PROYECTO / "data" / "sample" / "zeek_conn.json",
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
            "Ultima": grupo["Fecha"].max(),
        })
    hallazgos.sort(
        key=lambda h: (SEVERIDADES.index(h["Severidad"]), -h["Cantidad"])
    )
    return pd.DataFrame(hallazgos)


def con_iconos(tabla):
    """Añade un icono a la severidad solo para mostrarla."""
    return tabla.assign(
        Severidad=tabla["Severidad"].map(lambda v: f"{ICONOS[v]} {v}")
    )


def tarjeta(columna, titulo, valor, color):
    columna.markdown(
        f'<div class="tarjeta" style="border-top-color:{color}">'
        f'<span>{titulo}</span><strong>{valor:,}</strong></div>',
        unsafe_allow_html=True
    )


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
    return figura


def procesar_subidos(archivos):
    """Guarda los archivos subidos en una carpeta temporal y los procesa."""
    with tempfile.TemporaryDirectory() as carpeta:
        rutas = []
        for numero, archivo in enumerate(archivos):
            ruta = Path(carpeta) / f"{numero}.json"
            ruta.write_bytes(archivo.getvalue())
            rutas.append(ruta)
        events, errores = process(*rutas)
        for numero, archivo in enumerate(archivos):
            errores = [
                e.replace(str(rutas[numero]), archivo.name) for e in errores
            ]
    return events, errores


# ==========================================
# 1. CONFIGURACION DE LA PAGINA
# ==========================================

st.set_page_config(
    page_title="Sistema de Seguridad IoT",
    page_icon="🛡️",
    layout="wide"
)


# ==========================================
# 2. ESTILOS Y ENCABEZADO PRINCIPAL
# ==========================================

st.markdown("""
<style>
.block-container { padding-top: 4.5rem; }
.portada {
    background: linear-gradient(120deg, #123a6b, #14243b 70%);
    border: 1px solid #25466f; border-radius: 16px;
    padding: 1.4rem 1.8rem; margin-bottom: 1.2rem;
}
.portada h1 { margin: 0; padding: 0; font-size: 2rem; color: #fff; }
.portada p { margin: .35rem 0 0; color: #b9cbe4; }
.tarjeta {
    background: #171e28; border: 1px solid #263140;
    border-top: 4px solid; border-radius: 12px; padding: .9rem 1.1rem;
}
.tarjeta span { display: block; color: #9fb0c6; font-size: .85rem; }
.tarjeta strong { font-size: 2.1rem; color: #fff; }
</style>
<div class="portada" translate="no">
  <h1>🛡️ Sistema de Monitoreo de Seguridad IoT</h1>
  <p>Detección de eventos de red y recomendaciones de mitigación con IA</p>
</div>
""", unsafe_allow_html=True)


# ==========================================
# 3. ORIGEN DE LOS DATOS (MOTOR DE EVENTOS)
# ==========================================

st.sidebar.header("Origen de los datos")

opcion = st.sidebar.radio(
    "Selecciona:",
    ["Datos de ejemplo", "Ruta de un log", "Subir archivos" , "Pruebas almacenadas"]
)

events, errores = [], []

try:
    if opcion == "Datos de ejemplo":
        st.sidebar.caption("Datos ficticios incluidos en el proyecto.")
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

        rutas = verificar_prueba(prueba)

        st.sidebar.success(
            "Integridad SHA-256 verificada."
        )

        st.sidebar.caption("Registros disponibles:")

        for archivo in rutas:
            st.sidebar.text(archivo.name)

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
        events, errores = procesar_subidos(archivos)

except (OSError, ValueError, TypeError) as error:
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
columnas = st.columns(5)
tarjeta(columnas[0], "Total de eventos", len(eventos), AZUL)

for columna, nivel in zip(columnas[1:], SEVERIDADES):
    tarjeta(
        columna, f"{ICONOS[nivel]} {nivel}",
        int(cuenta.get(nivel, 0)), COLORES[nivel]
    )

st.write("")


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

resumen, detalle, analisis = st.tabs(
    ["📊 Resumen", "📋 Eventos", "🤖 Análisis con IA"]
)


# ==========================================
# 6. GRAFICOS Y TABLA
# ==========================================

with resumen:
    if visibles.empty:
        st.info("No hay eventos con los filtros actuales.")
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
                use_container_width=True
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
                use_container_width=True
            )

with detalle:
    st.caption(f"{len(visibles)} eventos con los filtros actuales.")
    st.dataframe(
        con_iconos(visibles.drop(columns=["Firma"])),
        use_container_width=True,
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

    st.dataframe(
        con_iconos(hallazgos.drop(columns=["Firma"])),
        use_container_width=True,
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

    # Se importa aquí para que el panel funcione aunque falte la clave.
    try:
        from analizador_ia import analizar_evento
        import configuracion
    except Exception as error:
        st.error(f"La IA no está disponible: {error}")
        return

    modelo = st.text_input(
        "Modelo de Gemini",
        value=getattr(configuracion, "GEMINI_MODEL", None)
        or os.getenv("GEMINI_MODEL", "")
    ).strip()

    st.caption(
        "Se envía a Google Gemini el resumen del hallazgo, sin las direcciones IP."
    )

    fila = hallazgos.loc[indice]

    # No se envían direcciones IP a un servicio externo.
    hallazgo = {
        "tipo": fila["Tipo"],
        "firma": fila["Firma"],
        "severidad": fila["Severidad"],
        "cantidad_de_eventos": int(fila["Cantidad"]),
        "puertos_de_destino": fila["Puertos"],
        "protocolos": fila["Protocolos"],
        "primera_vez": fila["Primera"],
        "ultima_vez": fila["Ultima"],
        "origen": "equipo de origen",
        "destino": "equipo de destino",
    }

    # La respuesta queda guardada y solo se muestra para su hallazgo.
    clave = f"{modelo}|{sorted(fila.to_dict().items())}"

    if st.button("Analizar y recomendar mitigación", type="primary"):
        if not modelo:
            st.warning("Escribe el nombre del modelo.")
        else:
            try:
                st.session_state.pop("analisis", None)
                with st.spinner("Consultando la IA..."):
                    respuesta = (analizar_evento(hallazgo, modelo) or "").strip()
                # El analizador devuelve los fallos como texto.
                if not respuesta:
                    st.error(
                        "La IA no devolvió texto. Inténtalo de nuevo."
                    )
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
        st.markdown(guardado[1])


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
