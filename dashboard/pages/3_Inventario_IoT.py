import sys
import json
import ipaddress
from pathlib import Path

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from dashboard.pruebas_locales import (
    listar_pruebas,
    verificar_prueba
)

from simulator.inventario import generar_inventario

st.set_page_config(
    page_title="Inventario IoT",
    page_icon="📡",
    layout="wide"
)

st.title("📡 Inventario de dispositivos IoT")

st.caption(
    "Sistema inteligente de seguridad IoT - ITLA"
)

st.info(
    "Identificacion pasiva de dispositivos mediante "
    "registros de Suricata y Zeek."
)

st.subheader("Configuracion del entorno")

entorno = st.selectbox(
    "Entorno",
    ["Laboratorio", "Panaderia", "Siglo 21"]
)

pruebas = listar_pruebas()

if not pruebas:
    st.warning("No hay pruebas almacenadas disponibles.")
    st.stop()

prueba = st.selectbox(
    "Seleccionar prueba almacenada",
    pruebas
)

subred = st.text_input(
    "Subred autorizada",
    placeholder="192.168.1.0/24"
)

st.button("Actualizar pruebas")

if st.button(
    "Generar inventario",
    type="primary",
    disabled=not subred.strip()
):
    st.session_state.pop("inventario_resultado", None)

    try:
        red = ipaddress.IPv4Network(
            subred.strip(),
            strict=False
        )

        rutas = verificar_prueba(prueba)

        with st.spinner("Procesando registros..."):
            resultado = generar_inventario(
                rutas,
                str(red)
            )

        resultado["entorno"] = entorno
        resultado["prueba"] = prueba
        resultado["modalidad"] = "inventario_pasivo"

        st.session_state["inventario_resultado"] = resultado

    except Exception as error:
        st.error(f"No se pudo generar el inventario: {error}")

resultado = st.session_state.get("inventario_resultado")

if not resultado:
    st.stop()

if (
    resultado["prueba"] != prueba
    or resultado["entorno"] != entorno
    or resultado["subred"] != subred.strip()
):
    st.info("La configuracion cambio. Genere un nuevo inventario.")
    st.stop()

st.success("Integridad SHA-256 verificada.")

st.divider()
st.subheader("Resumen del inventario")

dispositivos = resultado["dispositivos"]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Dispositivos observados",
    resultado["total_dispositivos"]
)

col2.metric(
    "Eventos procesados",
    resultado["total_eventos"]
)

col3.metric(
    "Dispositivos asociados a alertas",
    sum(
        1 for d in dispositivos
        if d["alertas_ids"] > 0
    )
)

if not dispositivos:
    st.warning(
        "No se observaron dispositivos "
        "dentro de la subred indicada."
    )
    st.stop()

filas = []

for d in dispositivos:
    filas.append({
        "Direccion IP": d["ip"],
        "Eventos": d["eventos"],
        "Alertas asociadas": d["alertas_ids"],
        "Protocolos": ", ".join(d["protocolos"]),
        "Puertos observados": ", ".join(
            str(p) for p in d["puertos_destino"]
            if p > 0
        ),
        "Servicios posibles": ", ".join(
            d["servicios_posibles"]
        ),
        "Comunicaciones": d["comunicaciones"]
    })

tabla = pd.DataFrame(filas)

st.subheader("Dispositivos observados")

st.dataframe(
    tabla,
    hide_index=True,
    width="stretch"
)

st.subheader("Actividad por dispositivo")

st.bar_chart(
    tabla.set_index("Direccion IP")[
        ["Eventos", "Alertas asociadas"]
    ]
)

st.subheader("Detalle del dispositivo")

seleccion = st.selectbox(
    "Seleccionar direccion IP",
    [d["ip"] for d in dispositivos]
)

equipo = next(
    d for d in dispositivos
    if d["ip"] == seleccion
)

st.write("**Protocolos observados:**")
st.write(", ".join(equipo["protocolos"]) or "Sin registros")

st.write("**Servicios posibles:**")
st.write(
    ", ".join(equipo["servicios_posibles"])
    or "No identificados"
)

st.write("**Firmas asociadas:**")

if equipo["firmas"]:
    for firma in equipo["firmas"]:
        st.text(firma)
else:
    st.info("No hay firmas asociadas al dispositivo.")

if resultado["avisos"]:
    with st.expander("Avisos de procesamiento"):
        for aviso in resultado["avisos"]:
            st.text(aviso)

st.divider()
st.subheader("Exportar evidencias")

col1, col2 = st.columns(2)

col1.download_button(
    "Descargar inventario JSON",
    json.dumps(
        resultado,
        indent=4,
        ensure_ascii=False
    ),
    file_name=f"inventario_{prueba}.json",
    mime="application/json"
)

col2.download_button(
    "Descargar inventario CSV",
    tabla.to_csv(index=False),
    file_name=f"inventario_{prueba}.csv",
    mime="text/csv"
)

st.warning(
    "Los dispositivos y servicios se infieren "
    "del trafico observado. No se confirma que "
    "sean equipos IoT ni que sean vulnerables. "
    "El inventario no garantiza cobertura total "
    "de la subred."
)
