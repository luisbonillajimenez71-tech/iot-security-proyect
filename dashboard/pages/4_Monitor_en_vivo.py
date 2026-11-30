import sys
from pathlib import Path

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from simulator.monitor_vivo import (
    REGISTRO,
    leer_trafico,
    resumir_trafico
)

st.set_page_config(
    page_title="Monitor de trafico",
    page_icon="📡",
    layout="wide"
)

st.title("📡 Monitor de trafico en vivo")

st.caption(
    "Sistema inteligente de seguridad IoT - ITLA"
)

st.info(
    "Visualizacion de metadatos de trafico "
    "observado dentro del alcance autorizado."
)

limite = st.select_slider(
    "Ventana de paquetes recientes",
    options=[100, 250, 500, 1000],
    value=500
)

actualizar = st.toggle(
    "Actualizacion automatica",
    value=True
)


@st.fragment(
    run_every=2 if actualizar else None
)
def monitor():
    eventos = leer_trafico(limite)
    resumen = resumir_trafico(eventos)

    if not REGISTRO.exists():
        st.warning(
            "Todavia no existe una captura en vivo."
        )
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Paquetes recientes",
        resumen["paquetes"]
    )

    c2.metric(
        "Direcciones observadas",
        resumen["direcciones"]
    )

    c3.metric(
        "Protocolos",
        len(resumen["protocolos"])
    )

    if not eventos:
        st.info("Sin paquetes reconocidos.")
        return

    izquierda, derecha = st.columns(2)

    with izquierda:
        st.subheader("Distribucion de protocolos")

        tabla = pd.DataFrame(
            resumen["protocolos"].items(),
            columns=["Protocolo", "Paquetes"]
        )

        st.bar_chart(
            tabla.set_index("Protocolo")
        )

    with derecha:
        st.subheader("Actividad por origen")

        tabla = pd.DataFrame(
            resumen["origenes"].items(),
            columns=["Origen", "Paquetes"]
        )

        st.bar_chart(
            tabla.set_index("Origen")
        )

    st.subheader("Trafico observado")

    datos = pd.DataFrame(
        list(reversed(eventos))
    )

    st.dataframe(
        datos,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Descargar metadatos CSV",
        datos.to_csv(index=False),
        file_name="trafico_reciente.csv",
        mime="text/csv"
    )


monitor()


from simulator.alertas_vivo import (
    REGISTRO_IDS,
    leer_alertas,
    resumir_alertas
)

st.divider()
st.header("Alertas de seguridad IDS")

st.caption(
    "Registros recientes generados por Suricata."
)

@st.fragment(run_every=2 if actualizar else None)
def mostrar_alertas():

    if not REGISTRO_IDS.is_file():
        st.info(
            "No existe un registro IDS en vivo."
        )
        return

    try:
        alertas = leer_alertas(limite)
    except OSError:
        st.error("No se pudo leer el registro IDS.")
        return

    resumen = resumir_alertas(alertas)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Alertas recientes",
        resumen["total"]
    )

    c2.metric(
        "Prioridad 1",
        resumen["por_severidad"].get("1", 0)
    )

    c3.metric(
        "Prioridad 2",
        resumen["por_severidad"].get("2", 0)
    )

    st.caption(
        "Ultima escritura del archivo: "
        + str(pd.Timestamp(
            REGISTRO_IDS.stat().st_mtime,
            unit="s", tz="UTC"
        ).tz_convert("America/Santo_Domingo"))
    )

    if not alertas:
        st.info("No hay alertas en la ventana leida.")
        return

    tabla = pd.DataFrame(
        list(reversed(alertas))
    )

    st.subheader("Distribucion de alertas")

    firmas = pd.DataFrame(
        resumen["por_firma"].items(),
        columns=["Firma", "Cantidad"]
    )

    st.bar_chart(
        firmas.set_index("Firma")
    )

    st.subheader("Detalle de alertas")

    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Descargar alertas CSV",
        tabla.to_csv(index=False),
        file_name="alertas_ids.csv",
        mime="text/csv"
    )

    st.caption(
        "Las alertas requieren interpretacion. "
        "Pueden corresponder a sesiones finalizadas."
    )


mostrar_alertas()

st.caption(
    "Actualizacion cada 2 segundos cuando esta "
    "habilitada. Los registros pueden corresponder "
    "a una captura ya finalizada."
)

st.warning(
    "El adaptador puente no garantiza visibilidad "
    "de todas las comunicaciones de la subred."
)
