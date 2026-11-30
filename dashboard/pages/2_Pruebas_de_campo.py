import sys
import json
from pathlib import Path

import streamlit as st
import pandas as pd

BASE = Path(__file__).resolve().parents[2]

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from simulator.campo import (
    validar_destino,
    verificar_conectividad,
    verificar_http,
)

st.set_page_config(
    page_title="Pruebas de campo IoT",
    page_icon="🌐",
    layout="wide"
)

st.title("🌐 Pruebas de campo IoT")

st.caption(
    "Sistema inteligente de seguridad IoT - ITLA"
)

st.info(
    "Validaciones reales no destructivas sobre "
    "dispositivos expresamente autorizados."
)


st.subheader("Planificacion con inteligencia artificial")

from simulator.planificador_campo import (
    generar_plan_campo, CATALOGO
)

from simulator.seguridad_servicios import (
    verificar_cabeceras,
    verificar_tls
)

permitidos = st.multiselect(
    "Verificaciones permitidas por el operador",
    list(CATALOGO),
    format_func=lambda x: CATALOGO[x]["nombre"]
)

if st.button(
    "Generar plan de campo con IA",
    disabled=not permitidos
):
    st.session_state.pop("plan_campo", None)

    try:
        with st.spinner("Generando plan..."):
            st.session_state["plan_campo"] = (
                generar_plan_campo(permitidos)
            )
    except Exception as error:
        st.error(
            f"No se pudo generar el plan: "
            f"{type(error).__name__}"
        )

plan_campo = st.session_state.get("plan_campo")

if plan_campo:
    ids = {x["id"] for x in plan_campo["casos"]}

    if not ids.issubset(set(permitidos)):
        st.session_state.pop("plan_campo", None)
        st.info("El alcance cambio. Genere un nuevo plan.")
    else:
        st.success("Plan generado y validado.")

        st.caption(
            f"Modelo: {plan_campo['modelo']} | "
            f"Tiempo: {plan_campo['tiempo_generacion']} s"
        )

        st.dataframe(
            pd.DataFrame(plan_campo["casos"]),
            hide_index=True
        )

        st.download_button(
            "Descargar plan de campo",
            json.dumps(
                plan_campo,
                indent=4,
                ensure_ascii=False
            ),
            file_name="plan_campo.json",
            mime="application/json"
        )

st.divider()

st.subheader("Configuracion del entorno")

entorno = st.selectbox(
    "Entorno",
    ["Laboratorio", "Panaderia", "Siglo 21"]
)

subred = st.text_input(
    "Subred autorizada",
    placeholder="192.168.1.0/24"
)

from dashboard.pruebas_locales import listar_pruebas

from simulator.alcance_campo import (
    obtener_dispositivos,
    validar_seleccion
)

origen = st.radio(
    "Origen de los dispositivos",
    ["Entrada manual", "Inventario almacenado"]
)

seleccion = []

if origen == "Entrada manual":
    destino = st.text_input(
        "IP del dispositivo autorizado",
        placeholder="192.168.1.8"
    )

    if destino:
        seleccion = [destino]

else:
    pruebas_disponibles = listar_pruebas()

    if not pruebas_disponibles:
        st.warning(
            "No hay pruebas almacenadas verificables."
        )
        st.stop()

    prueba_inventario = st.selectbox(
        "Prueba almacenada",
        pruebas_disponibles
    )

    if not subred:
        st.info("Introduzca la subred autorizada.")
        st.stop()

    try:
        equipos = obtener_dispositivos(
            prueba_inventario, subred
        )
    except (ValueError, OSError) as error:
        st.error(str(error))
        st.stop()

    st.success("Integridad SHA-256 verificada.")

    if not equipos:
        st.warning("No se observaron dispositivos.")
        st.stop()

    st.dataframe(
        pd.DataFrame(equipos),
        hide_index=True
    )

    direcciones = [x["ip"] for x in equipos]

    modalidad = st.radio(
        "Modalidad de seleccion",
        [
            "Dispositivo individual",
            "Seleccion multiple",
            "Todos los observados"
        ]
    )

    if modalidad == "Dispositivo individual":
        seleccion = [
            st.selectbox(
                "Seleccionar dispositivo",
                direcciones
            )
        ]

    elif modalidad == "Seleccion multiple":
        seleccion = st.multiselect(
            "Seleccionar dispositivos",
            direcciones
        )

    else:
        seleccion = direcciones.copy()

    if not seleccion:
        st.info("Seleccione los dispositivos.")
        st.stop()

    seleccion = validar_seleccion(
        seleccion, equipos, subred
    )

    st.metric(
        "Dispositivos seleccionados",
        len(seleccion)
    )

    st.caption(
        "Los dispositivos observados no se "
        "consideran automaticamente autorizados."
    )



    st.download_button(
        "Descargar alcance seleccionado",
        json.dumps({
            "entorno": entorno,
            "subred": subred,
            "prueba_origen": prueba_inventario,
            "dispositivos": seleccion
        }, indent=4),
        file_name="alcance_campo.json",
        mime="application/json"
    )



# Ejecucion de verificaciones autorizadas

from datetime import datetime, timezone
import hashlib
import time

modo_ejecucion = st.radio(
    "Modo de ejecucion",
    ["Verificacion manual", "Plan generado por IA"],
    key="modo_ejecucion_campo"
)

catalogo = {
    clave: datos["nombre"]
    for clave, datos in CATALOGO.items()
}

if modo_ejecucion == "Plan generado por IA":
    plan = st.session_state.get("plan_campo")

    if not plan:
        st.info("Genere primero un plan con IA.")
        st.stop()

    casos = [x["id"] for x in plan["casos"]]

    if not casos or any(
        x not in catalogo or x not in permitidos
        for x in casos
    ):
        st.error("El plan no coincide con las verificaciones permitidas.")
        st.stop()

else:
    caso = st.selectbox(
        "Tipo de verificacion",
        list(catalogo),
        format_func=lambda x: catalogo[x]
    )
    casos = [caso]

puerto = 80

if any(x in casos for x in ("CAM-02", "CAM-03")):
    puerto = st.selectbox(
        "Puerto HTTP autorizado",
        [80, 8080]
    )

puerto_tls = 443

if "CAM-04" in casos:
    puerto_tls = st.selectbox(
        "Puerto TLS autorizado",
        [443, 8443]
    )

try:
    destinos = list(dict.fromkeys(
        validar_destino(ip, subred)
        for ip in seleccion
    ))
except ValueError as error:
    st.error(str(error))
    st.stop()

if not destinos:
    st.info("Seleccione al menos un dispositivo.")
    st.stop()

if len(destinos) > 10:
    st.warning("Seleccione un maximo de 10 equipos por sesion.")
    st.stop()

st.subheader("Resumen de la ejecucion")

st.write("Dispositivos:", ", ".join(destinos))
st.write("Verificaciones:", ", ".join(
    catalogo[x] for x in casos
))

st.metric(
    "Total de comprobaciones",
    len(destinos) * len(casos)
)

alcance = {
    "entorno": entorno,
    "subred": subred,
    "destinos": destinos,
    "casos": casos,
    "puerto": puerto,
    "puerto_tls": puerto_tls
}

clave = hashlib.sha256(
    json.dumps(alcance, sort_keys=True).encode()
).hexdigest()

autorizado = st.checkbox(
    "Confirmo la autorizacion especifica para todos "
    "los dispositivos y verificaciones indicados.",
    key="autorizacion_" + clave
)

if st.button(
    "Ejecutar verificaciones autorizadas",
    type="primary",
    disabled=not autorizado
):
    st.session_state.pop("campo_lote", None)

    resultados = []
    total = len(destinos) * len(casos)
    progreso = st.progress(0)

    for ip in destinos:
        for caso in casos:

            inicio = datetime.now(
                timezone.utc
            ).isoformat()

            try:
                if caso == "CAM-01":
                    resultado = verificar_conectividad(
                        ip, subred
                    )
                elif caso == "CAM-02":
                    resultado = verificar_http(
                        ip, subred, puerto
                    )
                elif caso == "CAM-03":
                    resultado = verificar_cabeceras(
                        ip, subred, puerto
                    )
                elif caso == "CAM-04":
                    resultado = verificar_tls(
                        ip, subred, puerto_tls
                    )
                else:
                    raise ValueError("Caso desconocido.")

                resultado["error"] = None

            except Exception as error:
                resultado = {
                    "destino": ip,
                    "respuesta": None,
                    "error": type(error).__name__
                }

            resultado["caso"] = caso
            resultado["entorno"] = entorno
            resultado["modalidad"] = "campo_real"
            resultado["inicio_utc"] = inicio
            resultado["fin_utc"] = datetime.now(
                timezone.utc
            ).isoformat()

            resultados.append(resultado)

            progreso.progress(
                len(resultados) / total
            )

            time.sleep(1)

    st.session_state["campo_lote"] = {
        "clave": clave,
        "alcance": alcance,
        "modo": modo_ejecucion,
        "resultados": resultados
    }

lote = st.session_state.get("campo_lote")

if lote and lote["clave"] == clave:

    st.divider()
    st.subheader("Resultados consolidados")

    resultados = lote["resultados"]

    respuestas = sum(
        x.get("respuesta") is True
        for x in resultados
    )

    sin_respuesta = sum(
        x.get("respuesta") is False
        for x in resultados
    )

    errores = sum(
        x.get("respuesta") is None
        for x in resultados
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Comprobaciones", len(resultados))
    c2.metric("Con respuesta", respuestas)
    c3.metric("Sin respuesta", sin_respuesta)
    c4.metric("Errores", errores)

    tabla = pd.DataFrame(resultados)

    st.dataframe(tabla, hide_index=True)

    st.download_button(
        "Descargar evidencias JSON",
        json.dumps(
            lote,
            indent=4,
            ensure_ascii=False
        ),
        file_name="resultados_campo.json",
        mime="application/json"
    )

    st.download_button(
        "Descargar evidencias CSV",
        tabla.to_csv(index=False),
        file_name="resultados_campo.csv",
        mime="text/csv"
    )

    st.warning(
        "Una respuesta confirma disponibilidad, "
        "no una vulnerabilidad ni una deteccion IDS."
    )



# MODULO DE CORRELACION IDS

from simulator.correlacion import correlacionar
from dashboard.pruebas_locales import (
    listar_pruebas,
    verificar_prueba
)

st.divider()
st.header("Correlacion de eventos IDS")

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

if pruebas_ids:
    prueba_ids = st.selectbox(
        "Captura asociada a las verificaciones",
        pruebas_ids,
        key="captura_correlacion"
    )

    ip_sensor_ids = st.text_input(
        "Direccion IP del sensor durante la prueba",
        key="ip_sensor_correlacion"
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

        except (ValueError, OSError, TypeError, KeyError) as error:
            st.error(str(error))

else:
    st.info("No hay capturas almacenadas.")

resultado_ids = st.session_state.get(
    "resultado_correlacion"
)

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

    st.dataframe(tabla_ids)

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
