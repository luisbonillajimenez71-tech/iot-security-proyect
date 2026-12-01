"""Presentación SOC compartida. No inicia sensores ni consulta servicios externos."""

from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
import re

AZUL = "#4c9aff"
SEVERIDADES = ["Alta", "Media", "Baja", "Info"]
COLORES = {"Alta": "#ff637b", "Media": "#ffb454", "Baja": "#f5d76e", "Info": "#79a7d8"}
ZONA = "America/Santo_Domingo"
ETIQUETAS = {
    "case_id": "Caso", "escenario": "Escenario", "nombre": "Nombre",
    "descripcion": "Descripción", "categoria": "Categoría", "esperado": "Detección esperada",
    "detectado": "Detectado", "resultado": "Resultado", "eventos": "Eventos",
    "alertas": "Alertas", "categorias": "Categorías", "procesamiento_ms": "Procesamiento (ms)",
    "avisos": "Avisos", "modo": "Modo", "id": "Identificador", "objetivo": "Objetivo",
    "ip": "Dirección IP", "protocolos": "Protocolos", "servicios": "Servicios posibles",
    "destino": "Destino", "origen": "Origen", "puerto": "Puerto", "caso": "Caso",
    "prueba": "Prueba", "fecha": "Fecha (UTC)", "respuesta": "Respuesta",
    "duracion_ms": "Duración (ms)", "estado_http": "Estado HTTP", "error": "Error",
    "hallazgos": "Hallazgos", "detalle": "Detalle", "entorno": "Entorno",
    "modalidad": "Modalidad", "inicio_utc": "Inicio (UTC)", "fin_utc": "Fin (UTC)",
    "certificado_validado": "Certificado validado", "version_tls": "Versión TLS",
    "expiracion": "Vencimiento", "cabeceras_presentes": "Cabeceras presentes",
    "cabeceras_ausentes": "Cabeceras ausentes", "eventos_asociados": "Eventos asociados",
    "alertas_asociadas": "Alertas asociadas", "firmas": "Firmas",
    "trafico_observado": "Tráfico observado", "hora": "Hora del sensor",
    "puerto_origen": "Puerto de origen", "puerto_destino": "Puerto de destino",
    "protocolo": "Protocolo", "firma": "Firma", "sid": "SID", "severidad": "Severidad",
}


def iniciar_pagina(titulo, descripcion, modo):
    st.set_page_config(page_title=f"{titulo} | IoT Security Center", layout="wide")
    css = Path(__file__).with_name("styles.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")
    st.markdown(
        '<div class="soc-eyebrow"><svg class="soc-logo" viewBox="0 0 32 36" aria-hidden="true">'
        '<path d="M16 2 29 7v10c0 8-6 13-13 17C9 30 3 25 3 17V7Z" fill="none" stroke="#65acff" stroke-width="2"/>'
        '<path d="M16 10v15M9 15h14M9 15v7M23 15v7" fill="none" stroke="#b8d8ff" stroke-width="1.5"/>'
        '<circle cx="16" cy="10" r="2" fill="#65acff"/><circle cx="9" cy="23" r="2" fill="#65acff"/>'
        '<circle cx="23" cy="23" r="2" fill="#65acff"/></svg> IoT SECURITY CENTER <span class="soc-version">v2.0 RC</span></div>'
        f'<div class="soc-heading"><h1>{escape(titulo)}</h1>'
        f'<span class="soc-badge">{escape(modo)}</span></div>'
        f'<p class="soc-description">{escape(descripcion)}</p>',
        unsafe_allow_html=True,
    )


def contexto(modo, detalle):
    st.markdown(
        f'<div class="soc-context"><b>{escape(modo)}</b>'
        f'<span>{escape(detalle)}</span></div>', unsafe_allow_html=True,
    )


def indicadores(items):
    """Grilla responsive: (título, valor, detalle, color). Valores completos y escapados."""
    cards = []
    for titulo, valor, detalle, color in items:
        valor = f"{valor:,}".replace(",", " ") if isinstance(valor, int) else str(valor)
        color = color if color in {AZUL, *COLORES.values()} else AZUL
        cards.append(
            f'<div class="soc-kpi" style="--accent:{color}">'
            f'<span>{escape(titulo)}</span><strong>{escape(valor)}</strong>'
            f'<small>{escape(detalle)}</small></div>'
        )
    st.markdown('<div class="soc-kpis">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def vacio(titulo, ayuda):
    st.markdown(
        f'<div class="soc-empty"><h3>{escape(titulo)}</h3><p>{escape(ayuda)}</p></div>',
        unsafe_allow_html=True,
    )


def tabla_datos(datos, **kwargs):
    """Traduce solo la vista, conserva los esquemas originales de exportación."""
    vista = datos.copy() if isinstance(datos, pd.DataFrame) else pd.DataFrame(datos)
    for col in vista.select_dtypes(include="bool").columns:
        vista[col] = vista[col].map({True: "Sí", False: "No"})
    for col in ("severidad", "Severidad"):
        if col in vista:
            vista[col] = vista[col].replace({1: "Alta", 2: "Media", 3: "Baja"})
    vista = vista.rename(columns=ETIQUETAS)
    kwargs.setdefault("hide_index", True)
    kwargs.setdefault("width", "stretch")
    if "Severidad" in vista:
        vista = vista.style.map(
            lambda valor: f"color: {COLORES.get(str(valor), '#b9c8dd')}; font-weight: 600",
            subset=["Severidad"],
        )
    return st.dataframe(vista, **kwargs)


def estilo_grafico(figura):
    figura.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Segoe UI, sans-serif", color="#b9c8dd", size=13),
        colorway=[AZUL, "#52c7c3", "#a899ff", "#ffb454"],
        margin=dict(l=12, r=24, t=24, b=20),
        legend=dict(title=None, orientation="h", y=-0.25),
        xaxis=dict(gridcolor="#233247", zeroline=False),
        yaxis=dict(gridcolor="#233247", zeroline=False),
    )
    return figura


def grafico_barras(datos, **kwargs):
    """Sustituto de bar_chart para tablas indexadas con tooltip y zoom Plotly."""
    if datos.empty:
        return
    vista = datos.copy()
    una_serie = len(vista.columns) == 1
    vista.index.name = vista.index.name or "Categoría"
    eje = vista.index.name
    vista = vista.reset_index().melt(id_vars=eje, var_name="Serie", value_name="Valor")
    colores = {**COLORES, "VP": "#52c7c3", "VN": AZUL, "FP": "#ffb454", "FN": "#ff637b"}
    fig = px.bar(vista, x=eje, y="Valor", color=eje if una_serie else "Serie", barmode="group",
                 labels={"Valor": "Cantidad"}, color_discrete_map=colores)
    st.plotly_chart(estilo_grafico(fig), width="stretch", config={"displaylogo": False})


def serie_temporal(eventos, campo="timestamp", frecuencia="1min", zona=ZONA):
    """Agrupa solo marcas presentes: no rellena huecos ni fabrica actividad."""
    fechas = pd.to_datetime([e.get(campo) for e in eventos], errors="coerce", utc=True, format="mixed")
    validas = fechas.dropna().tz_convert(zona).floor(frecuencia)
    if len(validas) == 0:
        return pd.DataFrame(columns=["Hora", "Eventos"])
    return (pd.Series(validas).value_counts().sort_index().rename_axis("Hora")
            .reset_index(name="Eventos"))


def actividad_temporal(eventos, *, reales, campo="timestamp", zona=ZONA, clave="actividad", sinteticos=False):
    st.subheader("Actividad de red en el tiempo")
    if not reales and not sinteticos:
        vacio("Sin serie temporal de datos reales", "Selecciona registros reales y confirma su procedencia. "
              "Los datos sintéticos y de origen sin verificar no se muestran en esta vista.")
        return
    if sinteticos:
        contexto("Actividad sintética · datos ficticios", "Marcas de tiempo de simulación; no representan capturas ni sensores activos.")
    intervalo = st.selectbox("Intervalo de agrupación", ["1 minuto", "5 minutos", "1 hora"], key=clave)
    freq = {"1 minuto": "1min", "5 minutos": "5min", "1 hora": "1h"}[intervalo]
    serie = serie_temporal(eventos, campo, freq, zona)
    if serie.empty:
        vacio("No hay marcas de tiempo utilizables", "La fuente no contiene fechas válidas para esta vista.")
        return
    fig = px.bar(serie, x="Hora", y="Eventos", color_discrete_sequence=[AZUL])
    fig.update_traces(hovertemplate="%{x}<br>Registros: %{y}<extra></extra>")
    fig.update_layout(xaxis_title=f"Hora · {zona}", yaxis_title="Registros observados", height=300)
    st.plotly_chart(estilo_grafico(fig), width="stretch", config={"displaylogo": False})
    st.caption("Solo se cuentan registros con fecha válida de la fuente seleccionada. "
               "Los intervalos sin registros no implican ausencia de tráfico. No es una medida de caudal.")


def mostrar_recomendaciones(respuesta, offline=False):
    """Presenta secciones conocidas; no atribuye texto predefinido a una IA."""
    if offline:
        contexto("Ejemplo defensivo offline · predefinido", "No generado por Gemini. Solo ilustra recomendaciones sobre escenarios ficticios.")
    else:
        st.info("Análisis del proveedor: requiere revisión humana. No confirma ataques ni aplica mitigaciones.")
    if isinstance(respuesta, dict):
        for key, titulo in (("resumen", "Resumen"), ("evidencia_disponible", "Evidencia disponible"), ("riesgos", "Riesgos"),
                            ("recomendaciones_priorizadas", "Recomendaciones priorizadas"), ("limitaciones", "Limitaciones")):
            with st.expander(titulo, expanded=key in ("resumen", "recomendaciones_priorizadas")):
                value = respuesta.get(key)
                if isinstance(value, list):
                    for item in value:
                        st.markdown(f"- {item}")
                elif value:
                    st.markdown(str(value))
                else:
                    st.caption("No indicado en esta respuesta.")
    else:
        partes = re.split(r"(?m)^#{1,3}\s+", str(respuesta))
        secciones = []
        for parte in partes[1:]:
            titulo, _, cuerpo = parte.partition("\n")
            if titulo.strip().lower() in {"resumen", "evidencia disponible", "riesgos", "recomendaciones priorizadas", "limitaciones"}:
                secciones.append((titulo.strip(), cuerpo.strip()))
        if len(secciones) == 5:
            for titulo, cuerpo in secciones:
                with st.expander(titulo, expanded=titulo.lower() in ("resumen", "recomendaciones priorizadas")):
                    st.markdown(cuerpo)
        else:
            # Conservar respuestas libres sin ocultar información ni inventar secciones.
            st.markdown(str(respuesta))


def matriz_y_metricas(s):
    from evaluation.service import metricas
    from evaluation.demo import matriz_confusion
    m = metricas(s)
    if not s["runs"]:
        return
    if not s["runs"][-1]["resultados"]:
        vacio("Sin resultados medibles", "La última ejecución no produjo casos evaluables.")
        return
    if s["modalidad"] == "sintetica":
        values = m["clasificacion_sintetica"]
        c = matriz_confusion(s["runs"][-1]["resultados"])
        st.subheader("Matriz de confusión · simulación ejecutada")
        figura = px.imshow([[c["VN"], c["FP"]], [c["FN"], c["VP"]]], text_auto=True,
                            x=["Negativo", "Positivo"], y=["Negativo", "Positivo"],
                            labels={"x": "Resultado del motor", "y": "Resultado esperado", "color": "Casos"},
                            color_continuous_scale="Blues", aspect="auto")
        figura.update_layout(height=280)
        st.plotly_chart(estilo_grafico(figura), key=f"matriz_{s['id']}", width="stretch", config={"displaylogo": False})
        rows = [
            {"Métrica": "Precisión sintética", "Valor (%)": values.get("precision"), "Numerador": c["VP"], "Denominador": c["VP"] + c["FP"], "Origen": "VP / (VP + FP) · simulación"},
            {"Métrica": "Sensibilidad sintética", "Valor (%)": values.get("tasa_deteccion"), "Numerador": c["VP"], "Denominador": c["VP"] + c["FN"], "Origen": "VP / (VP + FN) · simulación"},
            {"Métrica": "Exactitud sintética", "Valor (%)": values.get("exactitud"), "Numerador": c["VP"] + c["VN"], "Denominador": sum(c.values()), "Origen": "(VP + VN) / casos · simulación"},
        ]
        tabla_datos(rows)
        st.caption("Porcentajes calculados desde los casos ejecutados. No estiman eficacia de sensores ni confirman vulnerabilidades reales.")
    else:
        tabla_datos([{"Métrica": "Disponibilidad de comprobaciones", "Valor (%)": m["disponibilidad_porcentaje"],
                      "Numerador": m["con_respuesta"], "Denominador": m["muestras_disponibilidad"], "Origen": "Campo: respuestas / resultados válidos; errores excluidos"},
                     {"Métrica": "Comprobaciones con alerta IDS", "Valor (%)": None, "Numerador": m["comprobaciones_con_alerta_ids"],
                      "Denominador": m["comprobaciones"], "Origen": "Correlación; no tasa general de detección"}])
    duracion = m.get('duracion_ejecucion_ms')
    correlacion = m.get('procesamiento_correlacion_ms')
    st.caption(f"Duración total de ejecución: {duracion if duracion is not None else 'N/D'} ms. "
               f"Procesamiento de correlación: {correlacion if correlacion is not None else 'N/D'} ms. Son medidas diferentes.")


def evidencia_archivo(ruta):
    """Describe un archivo. Su existencia/mtime nunca acredita salud del proceso."""
    try:
        info = Path(ruta).stat()
        if not Path(ruta).is_file():
            return "No disponible", "La ruta no es un archivo."
        if info.st_size == 0:
            return "Archivo vacío", "No hay registros disponibles."
        fecha = pd.Timestamp(info.st_mtime, unit="s", tz="UTC").tz_convert(ZONA)
        return "Archivo disponible", f"Última escritura: {fecha:%d/%m/%Y %H:%M:%S} (UTC−04:00)"
    except FileNotFoundError:
        return "Sin archivo", "No se encontró evidencia en esta ubicación."
    except OSError:
        return "No accesible", "No se pudieron consultar los metadatos del archivo."


def sensores(fuentes):
    st.subheader("Evidencia de sensores")
    items = []
    for nombre, ruta in fuentes:
        estado, detalle = evidencia_archivo(ruta)
        items.append((nombre, estado, detalle, AZUL))
    indicadores(items)
    st.caption("Estado de funcionamiento: no verificado. La existencia y la fecha del archivo "
               "no confirman que el proceso siga activo. Zeek se utiliza en el análisis de capturas; "
               "este panel no consulta su proceso.")
