"""Presentación SOC compartida. No inicia sensores ni consulta servicios externos."""

from html import escape
from pathlib import Path
from contextlib import contextmanager

import pandas as pd
import plotly.express as px
import streamlit as st
import re

from dashboard.theme import ESCALA_MATRIZ, SERIES, TEXTO_MATRIZ, css_tokens

AZUL = SERIES["blue"]
TURQUESA = SERIES["teal"]
SEMANTICOS = {"info": AZUL, "success": SERIES["green"], "warning": SERIES["amber"],
              "error": SERIES["red"], "neutral": SERIES["gray"]}
SEVERIDADES = ["Alta", "Media", "Baja", "Info"]
COLORES = dict(zip(SEVERIDADES, (SERIES["red"], SERIES["amber"], SERIES["indigo"], SERIES["gray"])))
PROTOCOLOS = {"TCP": AZUL, "UDP": TURQUESA, "ICMP": SERIES["violet"], "Otro": SERIES["gray"],
              "Sin identificar": SERIES["gray"], "-": SERIES["gray"]}
_TINTAS_KPI = {AZUL: "accent", SERIES["green"]: "success", SERIES["amber"]: "warning",
              SERIES["red"]: "error", SERIES["gray"]: "muted", SERIES["indigo"]: "severity-low"}
SERIE_GRAFICO = TURQUESA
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
    "alertas_ids": "Alertas IDS", "servicios_posibles": "Servicios posibles",
    "puertos_destino": "Puertos de destino", "comunicaciones": "Comunicaciones",
    "tipo": "Tipo", "creado_utc": "Creación (UTC)", "bytes": "Tamaño (bytes)",
    "sha256": "SHA-256", "revision": "Revisión",
}

# Iconos vectoriales locales: sin fuentes, imágenes ni solicitudes externas.
ICONOS = {
    "actividad": '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
    "escudo": '<path d="m12 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6Z"/><path d="m8 12 3 3 5-6"/>',
    "alerta": '<path d="m12 3 10 18H2Z"/><path d="M12 9v5m0 3v.1"/>',
    "dispositivos": '<rect x="3" y="3" width="18" height="12" rx="2"/><path d="M8 21h8m-4-6v6"/>',
    "archivo": '<path d="M14 2H5v20h14V7Z M14 2v6h5M8 12h8m-8 4h6"/>',
    "red": '<circle cx="12" cy="5" r="3"/><circle cx="5" cy="19" r="3"/><circle cx="19" cy="19" r="3"/><path d="M12 8v5H5v3m7-3h7v3"/>',
    "buscar": '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
    "analisis": '<path d="M12 2v4m0 12v4M2 12h4m12 0h4M5 5l2 2m10 10 2 2m0-14-2 2M7 17l-2 2"/><circle cx="12" cy="12" r="4"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19m0-14-1.4 1.4M6.4 17.6 5 19"/>',
    "luna": '<path d="M20.9 13.2A9 9 0 0 1 10.8 3.1a9 9 0 1 0 10.1 10.1Z"/>',
}


def icono(nombre):
    return ('<svg class="soc-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            + ICONOS.get(nombre, ICONOS["actividad"]) + '</svg>')


def icono_indicador(titulo):
    texto = titulo.casefold()
    if any(p in texto for p in ("alerta", "alta", "media", "baja")):
        return "alerta"
    if any(p in texto for p in ("direcci", "dispositivo", "equipo")):
        return "dispositivos"
    if any(p in texto for p in ("evidencia", "archivo")):
        return "archivo"
    if any(p in texto for p in ("protocolo", "comunicaci")):
        return "red"
    return "actividad"


def chip_html(texto, tono="info"):
    """Badge solo de presentación; el tono no determina ni comprueba ningún estado."""
    tono = tono if tono in SEMANTICOS else "neutral"
    return f'<span class="soc-chip soc-tone-{tono}"><i aria-hidden="true"></i>{escape(str(texto))}</span>'


def chips(items):
    st.markdown('<div class="soc-chips">' + ''.join(chip_html(t, tono) for t, tono in items) + '</div>', unsafe_allow_html=True)


def seccion(titulo, detalle="", *, icon="actividad", paso=None):
    """Encabezado compacto común; paso opcional, sin alterar el flujo de ejecución."""
    numero = f'<span class="soc-step">{escape(str(paso))}</span>' if paso else icono(icon)
    st.markdown(f'<div class="soc-section">{numero}<div><h2>{escape(titulo)}</h2>'
                + (f'<p>{escape(detalle)}</p>' if detalle else '') + '</div></div>', unsafe_allow_html=True)


@contextmanager
def panel(titulo=None, detalle="", *, icon="actividad", paso=None):
    """Agrupa widgets y acciones bajo un encabezado común."""
    with st.container() as contenedor:
        if titulo:
            seccion(titulo, detalle, icon=icon, paso=paso)
        yield contenedor


def superficie(clave):
    """Plano de trabajo con borde discreto para una vista de datos o acciones."""
    return st.container(key=f"superficie_{clave}")


def aviso(titulo, detalle="", *, tono="info"):
    """Bloque semántico de texto escapado. No interpreta Markdown recibido en datos."""
    tono = tono if tono in SEMANTICOS else "neutral"
    rol = "alert" if tono in ("warning", "error") else "status"
    simbolo = "alerta" if tono in ("warning", "error") else "escudo" if tono == "success" else "archivo"
    st.markdown(f'<div class="soc-note soc-tone-{tono}" role="{rol}">{icono(simbolo)}'
                f'<div><h3>{escape(str(titulo))}</h3><p>{escape(str(detalle))}</p></div></div>', unsafe_allow_html=True)


def panel_acciones(acciones, *, prefijo, titulo="Acciones rápidas", detalle=""):
    """Panel de navegación: tuplas (texto, página, icono Material), claves únicas por prefijo.

    Solo cambia de página al pulsar. Inicio/parada, autorizaciones y descargas conservan sus controles específicos.
    """
    if not acciones:
        return
    with st.container(key=f"{prefijo}_panel"):
        seccion(titulo, detalle, icon="red")
        columnas = st.columns(min(4, len(acciones)))
        for i, (texto, pagina, simbolo) in enumerate(acciones):
            if columnas[i % len(columnas)].button(texto, key=f"{prefijo}_{i}_{simbolo}", icon=f":material/{simbolo}:", width="stretch"):
                st.switch_page(pagina)


def estado_monitor(estado, detalle=""):
    """Solo presenta el estado recibido. Desconocido nunca se convierte en activo."""
    estados = {"activo": ("Monitoreo activo", "success"), "iniciando": ("Iniciando sensores", "info"),
               "deteniendo": ("Deteniendo de forma segura", "warning"), "detenido": ("Monitoreo detenido", "neutral"),
               "finalizado": ("Captura finalizada", "neutral"), "error": ("La captura requiere atención", "error"),
               "sin_permisos": ("Permisos insuficientes", "warning"),
               "timeout": ("Tiempo máximo de captura cumplido", "warning"),
               "sin_respuesta": ("Sin respuesta del controlador", "warning"),
               "no_disponible": ("Controlador no disponible", "neutral")}
    titulo, tono = estados.get(estado, ("Estado sin verificar", "neutral"))
    st.markdown(f'<div class="soc-monitor soc-tone-{tono}"><div class="soc-monitor-symbol">{icono("actividad")}</div>'
                f'<div><h2>{escape(titulo)}</h2><p>{escape(detalle)}</p></div></div>', unsafe_allow_html=True)


def iniciar_pagina(titulo, descripcion, modo=None):
    st.set_page_config(page_title=f"{titulo} | IoT Security Center", layout="wide")
    st.html(css_tokens())
    st.html(Path(__file__).with_name("styles.css"))
    etiqueta = f'<span class="soc-page-mode">{escape(modo)}</span>' if modo else ""
    st.markdown(
        f'<div class="soc-page-header"><div class="soc-page-title"><h1>{escape(titulo)}</h1>{etiqueta}</div>'
        f'<p class="soc-description">{escape(descripcion)}</p></div>',
        unsafe_allow_html=True,
    )


def contexto(modo, detalle):
    tono = "warning" if "sint" in modo.casefold() or "fictici" in modo.casefold() else "info"
    st.markdown(
        f'<div class="soc-context">{chip_html(modo, tono)}'
        f'<span>{escape(detalle)}</span></div>', unsafe_allow_html=True,
    )


def indicadores(items, *, destacado=False):
    """Grilla responsive: (título, valor, detalle, color). Valores completos y escapados."""
    cards = []
    for titulo, valor, detalle, color in items:
        valor = "N/D" if valor is None else f"{valor:,}".replace(",", " ") if isinstance(valor, int) else str(valor)
        tinta = _TINTAS_KPI.get(color, "accent")
        cards.append(
            f'<div class="soc-kpi" style="--accent:var(--soc-{tinta})">'
            f'<div class="soc-kpi-top"><span>{escape(titulo)}</span>'
            f'{icono(icono_indicador(titulo))}</div><strong>{escape(valor)}</strong>'
            f'<small>{escape(detalle)}</small></div>'
        )
    clase = "soc-kpis soc-kpis-featured" if destacado else "soc-kpis"
    st.markdown(f'<div class="{clase}">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def consola_eventos(texto, etiqueta, cantidad):
    """Consola visual de solo lectura; contenido nativo, sin interpretar HTML ni comandos."""
    st.markdown('<div class="soc-console-bar"><span>' + icono("actividad") + escape(etiqueta) + '</span>'
                f'<span>{escape(str(cantidad))} registros · SOLO LECTURA</span></div>', unsafe_allow_html=True)
    st.code(texto, language="text", wrap_lines=False)


def panorama_dashboard(procedencia, total, seleccionados, ultima=None, *, fuente=None, sesion=None, sensor=None):
    """Relaciona la fuente y la sesión con una consulta independiente al controlador."""
    estado = "Pendiente de lectura"
    if total is not None:
        estado = "Fuente sin eventos" if total == 0 else "Datos disponibles" if seleccionados else "Sin coincidencias en la selección"
    tono = "info" if seleccionados else "neutral"
    origen = "warning" if procedencia in ("Registros sintéticos", "Sin verificar") else "info"
    fecha = str(ultima) + " · UTC−04:00" if ultima is not None and pd.notna(ultima) and str(ultima) else "Sin fecha utilizable"
    sesion_html = f'<span class="soc-dashboard-session">Sesión <strong>{escape(sesion)}</strong></span>' if sesion else ""
    fuente_html = f'<span class="soc-dashboard-source">{escape(fuente)}</span>' if fuente else ""
    sensor_html = chip_html(*sensor) if sensor else ""
    conteo_html = chip_html(f"{seleccionados} de {total} eventos", tono) if total is not None else ""
    st.markdown(
        f'<div class="soc-dashboard-overview"><div class="soc-dashboard-context">{sesion_html}{fuente_html}'
        f'{chip_html(procedencia, origen)}{sensor_html}</div>'
        f'<div class="soc-dashboard-detail"><strong>{escape(estado)}</strong>{conteo_html}'
        f'<div class="soc-dashboard-freshness"><span>Último registro</span><time>{escape(fecha)}</time></div></div></div>',
        unsafe_allow_html=True,
    )


def vacio(titulo, ayuda):
    st.markdown(
        f'<div class="soc-empty">{icono("buscar")}<div><h3>{escape(titulo)}</h3><p>{escape(ayuda)}</p></div></div>',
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
            lambda _: "font-weight: 600",
            subset=["Severidad"],
        )
    return st.dataframe(vista, **kwargs)


def estilo_grafico(figura):
    # La plantilla de Streamlit adapta fondo, ejes, leyenda y modo de interacción
    # cuando cambia el tema, sin consultar st.context ni reconstruir la figura.
    figura.update_layout(
        template="streamlit", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_size=12,
        margin=dict(l=12, r=24, t=16, b=28),
        legend=dict(title=None, orientation="h", y=-0.16),
        xaxis=dict(zeroline=False, automargin=True, tickfont_size=11),
        yaxis=dict(zeroline=False, automargin=True, tickfont_size=11),
        title=dict(font_size=15), hovermode="closest", dragmode="pan",
        uniformtext=dict(minsize=10, mode="hide"),
    )
    return figura


def figura_dona(conteos, colores=None):
    """Cantidades de la selección; porcentajes calculados por Plotly, sin datos de relleno."""
    datos = pd.Series(conteos, dtype="float64")
    datos = datos[datos.notna() & (datos > 0) & (datos < float("inf"))]
    if datos.empty:
        return None
    colores = {**PROTOCOLOS, **COLORES, **(colores or {})}
    fig = px.pie(names=datos.index, values=datos.values, hole=.67,
                 color=datos.index, color_discrete_map=colores)
    estilo_grafico(fig)
    fig.update_traces(textinfo="none", sort=False,
                      hovertemplate="<b>%{label}</b><br>Cantidad: %{value:,.0f}<br>Porcentaje: %{percent:.1%}<extra></extra>")
    fig.update_layout(height=254, margin=dict(l=8, r=8, t=12, b=34),
                      legend=dict(x=.5, xanchor="center", y=-.04, font_size=12),
                      annotations=[dict(text=f"<b>{datos.sum():,.0f}</b>", x=.5, y=.55, showarrow=False, font_size=26),
                                   dict(text="registros", x=.5, y=.41, showarrow=False, font_size=12)])
    return fig


def desglose(conteos, colores=None, *, limite=None):
    paleta = {**PROTOCOLOS, **COLORES, **(colores or {})}
    filas = [(nombre, cantidad) for nombre, cantidad in conteos.items() if 0 < cantidad < float("inf")]
    total = sum(c for _, c in filas)
    if not total:
        vacio("Sin distribución", "La fuente no contiene registros para esta selección.")
        return
    elementos = []
    for nombre, cantidad in filas[:limite]:
        color = paleta.get(nombre, AZUL)
        porcentaje = f"{cantidad / total:.1%}".replace(".", ",")
        elementos.append(f'<li><i aria-hidden="true" style="--series:{color}"></i><span>{escape(str(nombre))}</span>'
                         f'<b>{cantidad:,.0f}<small>{porcentaje}</small></b></li>')
    st.html('<ul class="soc-breakdown">' + "".join(elementos) + "</ul>")


def grafico_dona(conteos, *, clave, colores=None, compacto=False):
    figura = figura_dona(conteos, colores)
    if figura is None:
        vacio("Sin registros para esta distribución", "Cambia los filtros o selecciona otra fuente.")
        return
    opciones = {"displaylogo": False, "displayModeBar": False}
    if compacto:
        figura.update_layout(height=136, showlegend=False, margin=dict(l=2, r=2, t=2, b=2))
        figura.layout.annotations[0].update(font_size=22)
        figura.layout.annotations[1].update(font_size=11)
        with st.container(key=f"dona_{clave}"):
            grafica, leyenda = st.columns([1, 1.15], gap="small", vertical_alignment="center")
            with grafica:
                st.plotly_chart(figura, key=clave, width="stretch", config=opciones)
            with leyenda:
                desglose(conteos, colores)
    else:
        st.plotly_chart(figura, key=clave, width="stretch", config=opciones)


def figura_ranking(conteos, limite=6, *, unidad="Registros"):
    """Top de frecuencias observadas. El porcentaje usa el total anterior al recorte."""
    datos = pd.Series(conteos, dtype="float64")
    datos = datos[datos.notna() & (datos > 0) & (datos < float("inf"))].sort_values(ascending=False)
    if datos.empty:
        return None
    total = datos.sum()
    datos = datos.head(limite)
    fig = px.bar(x=datos.values, y=datos.index, orientation="h", text=datos.values,
                 labels={"x": unidad, "y": ""}, color_discrete_sequence=[SERIE_GRAFICO])
    estilo_grafico(fig)
    fig.update_traces(customdata=(datos / total * 100).to_numpy().reshape(-1, 1), texttemplate="%{x:,.0f}",
                      textposition="outside", cliponaxis=False, marker_cornerradius=4,
                      hovertemplate=f"%{{y}}<br>{unidad}: %{{x:,.0f}}<br>Porcentaje del total: %{{customdata[0]:.1f}}%<extra></extra>")
    fig.update_layout(height=max(176, 34 * len(datos) + 38), showlegend=False,
                      margin=dict(l=8, r=38, t=8, b=24), yaxis=dict(autorange="reversed", title=None),
                      xaxis=dict(title=None, rangemode="tozero"))
    return fig


def grafico_ranking(conteos, *, clave, limite=6, unidad="Registros"):
    fig = figura_ranking(conteos, limite, unidad=unidad)
    if fig is None:
        vacio("Sin comunicaciones disponibles", "La fuente seleccionada no contiene registros que coincidan.")
        return
    st.plotly_chart(fig, key=clave, width="stretch", config={"displaylogo": False, "displayModeBar": False})


def grafico_barras(datos, **kwargs):
    """Sustituto de bar_chart para tablas indexadas con tooltip y zoom Plotly."""
    if datos.empty:
        return
    vista = datos.copy()
    una_serie = len(vista.columns) == 1
    vista.index.name = vista.index.name or "Categoría"
    eje = vista.index.name
    vista = vista.reset_index().melt(id_vars=eje, var_name="Serie", value_name="Valor")
    colores = {**COLORES, "VP": SEMANTICOS["success"], "VN": AZUL, "FP": SEMANTICOS["warning"], "FN": SEMANTICOS["error"]}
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


def actividad_temporal(eventos, *, reales, campo="timestamp", zona=ZONA, clave="actividad", sinteticos=False, compacto=False):
    if compacto:
        with st.container(key=f"intervalo_{clave}"):
            titulo, control = st.columns([3, 1], vertical_alignment="center", gap="small")
            with titulo:
                seccion("Actividad temporal", icon="actividad")
    else:
        st.subheader("Actividad de red en el tiempo")
    if not reales and not sinteticos:
        vacio("Procedencia sin verificar", "Confirma si la fuente es real o sintética para consultar su actividad temporal.")
        return
    if sinteticos and not compacto:
        contexto("Actividad sintética · datos ficticios", "Marcas de tiempo de simulación; no representan capturas ni sensores activos.")
    intervalos = ["1 minuto", "5 minutos", "1 hora"]
    if compacto:
        intervalo = control.selectbox("Intervalo de agrupación", intervalos, key=clave, label_visibility="collapsed")
    else:
        intervalo = st.selectbox("Intervalo de agrupación", intervalos, key=clave)
    freq = {"1 minuto": "1min", "5 minutos": "5min", "1 hora": "1h"}[intervalo]
    serie = serie_temporal(eventos, campo, freq, zona)
    if serie.empty:
        vacio("No hay marcas de tiempo utilizables", "La fuente no contiene fechas válidas para esta vista.")
        return
    fig = px.bar(serie, x="Hora", y="Eventos", color_discrete_sequence=[SERIE_GRAFICO])
    fig.update_traces(hovertemplate="%{x|%d/%m/%Y %H:%M}<br>Registros del intervalo: %{y}<extra></extra>")
    fig.update_layout(xaxis_title=f"Hora · {zona}", yaxis_title="Registros observados", height=164 if compacto else 280)
    estilo_grafico(fig)
    if compacto:
        fig.update_layout(margin=dict(l=8, r=12, t=8, b=26))
        fig.update_traces(width=pd.to_timedelta(freq).total_seconds() * 800, marker_cornerradius=3)
        un_dia = serie["Hora"].dt.normalize().nunique() == 1
        zona_visible = "RD · UTC−04:00" if zona == ZONA else zona
        texto_eje = f"{serie['Hora'].iloc[0]:%d/%m/%Y} · {zona_visible}" if un_dia else zona_visible
        fig.update_xaxes(title=texto_eje, tickformat="%H:%M" if un_dia else "%d/%m<br>%H:%M", showgrid=False)
        fig.update_yaxes(title="Eventos", rangemode="tozero", tickformat="d")
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    if not compacto:
        st.caption("Solo se cuentan registros con fecha válida de la fuente seleccionada. "
                   "Los intervalos sin registros no implican ausencia de tráfico. No es una medida de caudal.")


def paquetes_por_segundo(filas, *, compacto=False):
    """Conteo por segundo de líneas tcpdump decodificadas en la ventana, nunca EVE flows."""
    seccion("Paquetes observados por segundo", icon="actividad")
    serie = serie_temporal(filas, frecuencia="1s")
    if serie.empty:
        vacio("Sin fechas utilizables", "No se calcula una tasa sin marcas de tiempo observadas.")
        return
    fig = px.bar(serie, x="Hora", y="Eventos", labels={"Eventos": "Paquetes observados"}, color_discrete_sequence=[AZUL])
    fig.update_traces(hovertemplate="%{x}<br>Paquetes de la ventana: %{y}<extra></extra>")
    fig.update_layout(height=190 if compacto else 260, yaxis_title="Paquetes / segundo observado")
    st.plotly_chart(estilo_grafico(fig), key="paquetes_por_segundo", width="stretch", config={"displaylogo": False})
    st.caption("Conteo de paquetes IPv4 interpretados de tcpdump, limitado por la ventana y los filtros. "
               "El primer y último segundo pueden estar incompletos; no mide caudal total ni rellena segundos sin registros.")


def mostrar_recomendaciones(respuesta, offline=False):
    """Presenta secciones conocidas; no atribuye texto predefinido a una IA."""
    if offline:
        contexto("Ejemplo defensivo offline · predefinido", "No generado por Gemini. Solo ilustra recomendaciones sobre escenarios ficticios.")
    else:
        aviso("Revisión humana requerida", "El análisis del proveedor no confirma ataques ni aplica mitigaciones.")
    titulos = ("Resumen", "Evidencia disponible", "Riesgos", "Recomendaciones priorizadas", "Limitaciones")
    if isinstance(respuesta, dict):
        secciones = {t: respuesta.get(t.lower().replace(" ", "_")) for t in titulos}
    else:
        texto = str(respuesta).replace("![", "[")  # No cargar imágenes externas de una respuesta del proveedor.
        secciones = {}
        for parte in re.split(r"(?m)^#{1,3}\s+", texto)[1:]:
            titulo, _, cuerpo = parte.partition("\n")
            secciones[titulo.strip().lower()] = cuerpo.strip()
        if any(t.lower() not in secciones for t in titulos):
            st.markdown(texto)
            return
        secciones = {t: secciones[t.lower()] for t in titulos}

    def contenido(titulo):
        valor = secciones[titulo]
        if isinstance(valor, list) and valor:
            for item in valor:
                st.markdown(f"- {item}")
        elif valor:
            st.markdown(str(valor))
        else:
            st.caption("No indicado en esta respuesta.")

    with st.container():
        lectura, acciones = st.columns([1, 1.2], gap="medium")
        with lectura:
            seccion("Resumen", icon="analisis")
            contenido("Resumen")
            with st.expander("Evidencia disponible"):
                contenido("Evidencia disponible")
        with acciones:
            seccion("Recomendaciones priorizadas", icon="escudo")
            contenido("Recomendaciones priorizadas")
            for titulo in ("Riesgos", "Limitaciones"):
                with st.expander(titulo):
                    contenido(titulo)


def _tabla_metricas(filas, **kwargs):
    datos = pd.DataFrame(filas)
    if datos["Valor (%)"].isna().any():
        datos["Valor (%)"] = datos["Valor (%)"].map(lambda v: "N/D" if pd.isna(v) else f"{v:.2f}")
    with st.container(key="tabla_metricas_pantalla"):
        tabla_datos(datos, **kwargs)
    _tabla_metricas_impresion(filas)


def _tabla_metricas_impresion(filas):
    # La tabla nativa es un lienzo interactivo. En papel se necesitan celdas que puedan ajustarse al ancho.
    texto = pd.DataFrame(filas).to_html(index=False, classes="soc-metricas-impresion", na_rep="N/D", border=0)
    st.html(texto)


def matriz_y_metricas(s, *, en_paralelo=False):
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
        if en_paralelo:
            with st.container(key="metricas_pareja"):
                matriz, medidas = st.columns([3, 5], gap="medium")
        else:
            matriz, medidas = st.container(), st.container()
        with matriz:
            seccion("Matriz de confusión", "Casos de la última simulación ejecutada.", icon="actividad")
            figura = px.imshow([[c["VN"], c["FP"]], [c["FN"], c["VP"]]], text_auto=True,
                                x=["Negativo", "Positivo"], y=["Negativo", "Positivo"],
                                labels={"x": "Resultado del motor", "y": "Resultado esperado", "color": "Casos"},
                                color_continuous_scale=ESCALA_MATRIZ, aspect="auto")
            figura.update_traces(xgap=2, ygap=2, textfont=dict(color=TEXTO_MATRIZ, size=16))
            figura.update_layout(height=168 if en_paralelo else 218, coloraxis_showscale=False)
            estilo_grafico(figura).update_layout(margin=dict(l=8, r=8, t=5, b=20))
            with st.container(key="matriz_metricas_pantalla"):
                st.plotly_chart(figura, key=f"matriz_{s['id']}", width="stretch",
                                config={"displaylogo": False, "displayModeBar": False})
            _tabla_metricas_impresion([
                {"Resultado esperado": "Negativo", "Motor negativo": c["VN"], "Motor positivo": c["FP"]},
                {"Resultado esperado": "Positivo", "Motor negativo": c["FN"], "Motor positivo": c["VP"]},
            ])
        rows = [
            {"Métrica": "Precisión sintética", "Valor (%)": values.get("precision"), "Numerador": c["VP"], "Denominador": c["VP"] + c["FP"], "Fórmula": "VP / (VP + FP)"},
            {"Métrica": "Sensibilidad sintética", "Valor (%)": values.get("tasa_deteccion"), "Numerador": c["VP"], "Denominador": c["VP"] + c["FN"], "Fórmula": "VP / (VP + FN)"},
            {"Métrica": "Exactitud sintética", "Valor (%)": values.get("exactitud"), "Numerador": c["VP"] + c["VN"], "Denominador": sum(c.values()), "Fórmula": "(VP + VN) / casos"},
        ]
        with medidas:
            if en_paralelo:
                seccion("Medidas de clasificación", "Numerador y denominador por métrica.", icon="actividad")
            _tabla_metricas(rows, row_height=30, column_config={
                "Métrica": st.column_config.TextColumn(width=150),
                "Valor (%)": st.column_config.Column(width=82),
                "Numerador": st.column_config.NumberColumn(width=92),
                "Denominador": st.column_config.NumberColumn(width=105),
                "Fórmula": st.column_config.TextColumn(width=118),
            })
            st.caption("Porcentajes calculados desde los casos ejecutados. No estiman eficacia de sensores ni confirman vulnerabilidades reales.")
    else:
        _tabla_metricas([{"Métrica": "Disponibilidad de comprobaciones", "Valor (%)": m["disponibilidad_porcentaje"],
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
