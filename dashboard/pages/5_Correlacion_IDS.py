import sys
from pathlib import Path
import json
import hashlib
import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))
from dashboard.ui import iniciar_pagina, tabla_datos, contexto
iniciar_pagina("Correlación IDS", "Relaciona comprobaciones históricas con evidencia de Suricata y Zeek.", "Históricos")
contexto("Evidencia histórica", "La procedencia depende del archivo cargado; SHA-256 comprueba integridad, no autenticidad.")
# MODULO DE CORRELACION IDS

from simulator.correlacion import correlacionar
from dashboard.pruebas_locales import (
    listar_pruebas,
    verificar_prueba
)

st.divider()
st.header("Correlación de eventos IDS")

st.caption(
    "Relaciona las verificaciones realizadas "
    "con los registros de Suricata y Zeek."
)

evidencia_ids = st.file_uploader(
    "Evidencia JSON de las verificaciones",
    type=["json"],
    key="evidencia_correlacion"
)

pruebas_ids = listar_pruebas()
contexto_actual = None

if pruebas_ids:
    prueba_ids = st.selectbox(
        "Captura asociada a las verificaciones",
        pruebas_ids,
        key="captura_correlacion"
    )

    ip_sensor_ids = st.text_input(
        "Dirección IP del sensor durante la prueba",
        key="ip_sensor_correlacion"
    )
    contexto_actual = (
        prueba_ids, ip_sensor_ids.strip(),
        hashlib.sha256(evidencia_ids.getvalue()).hexdigest() if evidencia_ids is not None else None,
    )

    st.caption(
        "Seleccione una captura realizada durante "
        "las mismas verificaciones."
    )

    if st.button(
        "Correlacionar con Suricata y Zeek",
        key="ejecutar_correlacion"
    ):
        st.session_state.pop(
            "resultado_correlacion", None
        )

        try:
            if evidencia_ids is None:
                raise ValueError(
                    "Seleccione una evidencia JSON."
                )

            import json

            datos = json.loads(
                evidencia_ids.getvalue()
            )

            if isinstance(datos, dict):
                datos = datos.get("resultados")

            if not isinstance(datos, list) or not datos:
                raise ValueError(
                    "Formato de evidencia no reconocido."
                )

            for dato in datos:
                if not isinstance(dato, dict):
                    raise ValueError(
                        "Registro de prueba invalido."
                    )

                for campo in (
                    "destino", "caso",
                    "inicio_utc", "fin_utc"
                ):
                    if not dato.get(campo):
                        raise ValueError(
                            f"Campo requerido: {campo}"
                        )

            rutas_ids = verificar_prueba(prueba_ids)

            resultado_ids = correlacionar(
                datos,
                rutas_ids,
                ip_sensor_ids.strip()
            )

            resultado_ids["captura"] = prueba_ids
            resultado_ids["ip_sensor"] = ip_sensor_ids
            resultado_ids["evidencia"] = evidencia_ids.name

            st.session_state[
                "resultado_correlacion"
            ] = resultado_ids
            st.session_state["contexto_correlacion"] = contexto_actual

        except (ValueError, OSError, TypeError, KeyError) as error:
            st.error(str(error))

else:
    st.info("No hay capturas almacenadas.")

resultado_ids = st.session_state.get(
    "resultado_correlacion"
)

if resultado_ids and st.session_state.get("contexto_correlacion") != contexto_actual:
    st.info("La selección cambió. Vuelve a correlacionar para mostrar resultados de la evidencia actual.")
    resultado_ids = None

if resultado_ids:
    import json
    import pandas as pd

    st.subheader("Resultados de correlacion")

    st.caption(
        "Captura analizada: "
        + resultado_ids["captura"]
    )

    columnas_ids = st.columns(3)

    columnas_ids[0].metric(
        "Comprobaciones",
        resultado_ids["total_comprobaciones"]
    )

    columnas_ids[1].metric(
        "Con eventos asociados",
        resultado_ids["con_eventos"]
    )

    columnas_ids[2].metric(
        "Con alertas asociadas",
        resultado_ids["con_alertas"]
    )

    tabla_ids = pd.DataFrame(
        resultado_ids["resultados"]
    )

    tabla_datos(tabla_ids)

    if resultado_ids["avisos"]:
        with st.expander("Avisos de procesamiento"):
            for aviso in resultado_ids["avisos"]:
                st.text(aviso)

    st.download_button(
        "Descargar correlacion JSON",
        json.dumps(
            resultado_ids,
            indent=4,
            ensure_ascii=False
        ),
        file_name="correlacion_ids.json",
        mime="application/json"
    )

    st.download_button(
        "Descargar correlacion CSV",
        tabla_ids.to_csv(index=False),
        file_name="correlacion_ids.csv",
        mime="text/csv"
    )

    st.warning(
        "La coincidencia temporal y de direcciones "
        "no demuestra causalidad. Una alerta asociada "
        "no confirma necesariamente un ataque."
    )
