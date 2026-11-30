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

st.set_page_config(
    page_title="Simulacion de ataques con IA",
    page_icon="🧪",
    layout="wide"
)

st.title("🧪 Simulacion de ataques con IA")

st.caption(
    "Sistema inteligente de seguridad IoT - ITLA"
)

st.info(
    "Simulacion offline mediante registros sinteticos. "
    "No se generan ataques ni conexiones contra equipos reales."
)

st.subheader("Configuracion")

col1, col2 = st.columns(2)

with col1:
    cantidad = st.slider(
        "Cantidad de escenarios",
        min_value=1,
        max_value=20,
        value=5
    )

with col2:
    complejidad = st.selectbox(
        "Complejidad",
        ["basica", "intermedia", "avanzada"],
        index=1
    )

with st.expander("Catalogo de escenarios"):
    st.dataframe(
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

if plan:
    st.subheader("Plan generado por IA")

    st.caption(
        f"Modelo: {plan.get('modelo')} | "
        f"Tiempo: {plan.get('segundos_generacion')} s"
    )

    st.dataframe(
        pd.DataFrame(plan["casos"]),
        hide_index=True
    )

    if st.button(
        "Ejecutar simulacion offline",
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
        "Deteccion",
        porcentaje(m["tasa_deteccion"])
    )
    columnas[1].metric(
        "Precision",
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
    st.dataframe(tabla, hide_index=True)

    st.subheader("Distribucion de resultados")

    st.bar_chart(pd.DataFrame({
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
        "Estas metricas evaluan registros sinteticos "
        "y no demuestran eficacia frente a ataques reales."
    )
