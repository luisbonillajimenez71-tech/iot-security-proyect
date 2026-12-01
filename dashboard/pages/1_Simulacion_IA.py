import sys
import json
from pathlib import Path

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from simulator.escenarios import listar_escenarios
from simulator.evaluador import ejecutar_plan

from dashboard.ui import (iniciar_pagina, contexto, tabla_datos, grafico_barras, vacio, sensores, actividad_temporal)
iniciar_pagina('Simulación sintética', 'Evalúa escenarios con registros sintéticos sin generar tráfico contra dispositivos.', 'Sintéticos')
st.caption("La planificación consulta Gemini. La ejecución evalúa registros sintéticos de forma local.")

st.info(
    "Simulación offline mediante registros sintéticos. "
    "No se generan ataques ni conexiones contra equipos reales."
)

st.subheader("Configuración")

col1, col2 = st.columns(2)

with col1:
    cantidad = st.slider(
        "Cantidad de escenarios",
        min_value=2,
        max_value=20,
        value=5
    )

with col2:
    complejidad = st.selectbox(
        "Complejidad",
        ["basica", "intermedia", "avanzada"],
        format_func=lambda x: {"basica": "Básica", "intermedia": "Intermedia", "avanzada": "Avanzada"}[x],
        index=1
    )

with st.expander("Catálogo de escenarios"):
    tabla_datos(
        pd.DataFrame(listar_escenarios()),
        hide_index=True
    )

if st.button(
    "Generar plan con inteligencia artificial",
    type="primary"
):
    st.session_state.pop("sim_plan", None)
    st.session_state.pop("sim_resultado", None)

    try:
        from simulator.generador_ia import generar_plan

        with st.spinner("Generando escenarios..."):
            plan = generar_plan(
                cantidad=cantidad,
                complejidad=complejidad
            )

        st.session_state["sim_plan"] = plan

    except Exception as error:
        st.error(
            f"No se pudo generar el plan: "
            f"{type(error).__name__}"
        )

plan = st.session_state.get("sim_plan")

if plan and (plan.get("cantidad") != cantidad or plan.get("complejidad") != complejidad):
    st.session_state.pop("sim_plan", None)
    st.session_state.pop("sim_resultado", None)
    plan = None
    st.info("La configuración cambió. Genera un nuevo plan para los parámetros seleccionados.")

if not plan:
    vacio("Plan de simulación pendiente", "Selecciona la cantidad y complejidad, genera un plan y revisa los escenarios antes de ejecutarlos.")

if plan:
    st.subheader("Plan generado por IA")

    st.caption(
        f"Modelo: {plan.get('modelo')} | "
        f"Tiempo: {plan.get('segundos_generacion')} s"
    )

    tabla_datos(
        pd.DataFrame(plan["casos"]),
        hide_index=True
    )

    if st.button(
        "Ejecutar simulación offline",
        type="primary"
    ):
        st.session_state.pop("sim_resultado", None)

        try:
            with st.spinner("Evaluando escenarios..."):
                resultado = ejecutar_plan(plan)

            st.session_state["sim_resultado"] = resultado

        except Exception as error:
            st.error(f"Error de simulacion: {error}")

resultado = st.session_state.get("sim_resultado")

if resultado:
    st.divider()
    st.subheader("Resultados experimentales")

    m = resultado["metricas"]

    def porcentaje(valor):
        return "N/D" if valor is None else f"{valor}%"

    columnas = st.columns(4)

    columnas[0].metric("Verdaderos positivos", m["VP"])
    columnas[1].metric("Verdaderos negativos", m["VN"])
    columnas[2].metric("Falsos positivos", m["FP"])
    columnas[3].metric("Falsos negativos", m["FN"])

    columnas = st.columns(4)

    columnas[0].metric(
        "Detección",
        porcentaje(m["tasa_deteccion"])
    )
    columnas[1].metric(
        "Precisión",
        porcentaje(m["precision"])
    )
    columnas[2].metric(
        "Exactitud",
        porcentaje(m["exactitud"])
    )
    columnas[3].metric(
        "Falsos positivos",
        porcentaje(m["falsos_positivos"])
    )

    st.metric(
        "Procesamiento promedio",
        f"{m['procesamiento_promedio_ms']} ms"
    )

    tabla = pd.DataFrame(resultado["casos"])

    st.subheader("Detalle de los escenarios")
    tabla_datos(tabla, hide_index=True)

    st.subheader("Distribución de resultados")

    grafico_barras(pd.DataFrame({
        "Resultado": ["VP", "VN", "FP", "FN"],
        "Cantidad": [
            m["VP"], m["VN"], m["FP"], m["FN"]
        ]
    }).set_index("Resultado"))

    st.subheader("Exportar evidencias")

    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            "Descargar resultados JSON",
            json.dumps(
                resultado,
                indent=4,
                ensure_ascii=False
            ),
            file_name="resultados_simulacion.json",
            mime="application/json"
        )

    with col2:
        st.download_button(
            "Descargar resultados CSV",
            tabla.to_csv(index=False).encode("utf-8-sig"),
            file_name="resultados_simulacion.csv",
            mime="text/csv"
        )

    st.warning(
        "Estas metricas evaluan registros sintéticos "
        "y no demuestran eficacia frente a ataques reales."
    )
