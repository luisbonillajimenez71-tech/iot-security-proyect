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

from dashboard.ui import (iniciar_pagina, contexto, tabla_datos, grafico_barras, vacio, sensores, actividad_temporal)
iniciar_pagina('Inventario IoT', 'Activos y servicios posibles inferidos de registros de Suricata y Zeek.', 'Históricos')

contexto("Históricos · procedencia sin verificar", "El inventario no confirma que un activo sea IoT ni que un servicio está disponible.")

st.info(
    "Identificación pasiva de dispositivos mediante "
    "registros de Suricata y Zeek."
)

st.subheader("Configuración del entorno")

entorno = st.selectbox(
    "Entorno",
    ["Laboratorio", "Panadería", "Siglo 21"]
)

pruebas = listar_pruebas()

if not pruebas:
    vacio("No hay exportaciones disponibles", "Exporta una captura desde Kali con scripts/export.sh y coloca la carpeta completa con su manifiesto en LAB_DIR/export.")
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
    vacio("Inventario pendiente", "Selecciona una exportación, indica la subred y pulsa Generar inventario. Solo se incluirán los activos observados en los registros.")
    st.stop()

try:
    subred_actual = str(ipaddress.IPv4Network(subred.strip(), strict=False))
except ValueError:
    subred_actual = None

if (
    resultado["prueba"] != prueba
    or resultado["entorno"] != entorno
    or resultado["subred"] != subred_actual
):
    st.info("La configuración cambió. Genere un nuevo inventario.")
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
        "Dirección IP": d["ip"],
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

tabla_datos(
    tabla,
    hide_index=True,
    width="stretch"
)

st.subheader("Actividad por dispositivo")

grafico_barras(
    tabla.set_index("Dirección IP")[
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
