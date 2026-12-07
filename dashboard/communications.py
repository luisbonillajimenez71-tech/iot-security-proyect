"""Mapa lógico de los pares presentes en la tabla de comunicaciones."""
from collections import Counter, defaultdict
from html import escape
from ipaddress import ip_address
from math import cos, pi, sin, sqrt

import plotly.graph_objects as go
import streamlit as st

from dashboard.ui import AZUL, TURQUESA, estilo_grafico, seccion, vacio


def figura_comunicaciones(comunicaciones, limite=14):
    pares = defaultdict(Counter)
    for fila in comunicaciones:
        origen, destino = fila["Origen"], fila["Destino"]
        if not isinstance(origen, str) or not isinstance(destino, str) or origen == destino:
            continue
        try:
            ip_address(origen)
            ip_address(destino)
        except ValueError:
            continue
        pares[tuple(sorted((origen, destino)))][(origen, destino, fila["Protocolo"])] += fila["Registros"]
    enlaces = sorted(pares.items(), key=lambda par: (-par[1].total(), par[0]))[:limite]
    if not enlaces:
        return None

    pesos = Counter()
    for (a, b), desglose in enlaces:
        pesos[a] += desglose.total()
        pesos[b] += desglose.total()
    principal = max(pesos, key=pesos.get)
    periferia = sorted(pesos.keys() - {principal})
    posiciones = {principal: (0., 0.)}
    if len(periferia) == 1:
        posiciones = {principal: (-.65, 0.), periferia[0]: (.65, 0.)}
    else:
        for i, ip in enumerate(periferia):
            angulo = 2 * pi * i / len(periferia)
            posiciones[ip] = (cos(angulo), .8 * sin(angulo))

    figura = go.Figure()
    mx, my, detalles = [], [], []
    maximo = enlaces[0][1].total()
    for (a, b), desglose in enlaces:
        x1, y1 = posiciones[a]
        x2, y2 = posiciones[b]
        figura.add_scatter(x=[x1, x2], y=[y1, y2], mode="lines", hoverinfo="skip",
                           line=dict(color=TURQUESA, width=1 + 3 * sqrt(desglose.total() / maximo)))
        mx.append((x1 + x2) / 2)
        my.append((y1 + y2) / 2)
        detalles.append("<br>".join(f"{escape(src)} → {escape(dst)} · {escape(str(proto or 'Sin identificar'))}: {n}"
                                    for (src, dst, proto), n in desglose.most_common()))
    figura.add_scatter(x=mx, y=my, mode="markers", customdata=detalles, hovertemplate="%{customdata}<extra></extra>",
                       marker=dict(size=10, color=TURQUESA, opacity=.42))
    ips = list(posiciones)
    figura.add_scatter(x=[p[0] for p in posiciones.values()], y=[p[1] for p in posiciones.values()],
                       mode="markers+text", text=ips, textposition="top center", customdata=[pesos[ip] for ip in ips],
                       hovertemplate="%{text}<br>Registros en los enlaces mostrados: %{customdata}<extra></extra>",
                       marker=dict(color=AZUL, size=[20 if ip == principal else 14 for ip in ips]))
    estilo_grafico(figura)
    figura.update_layout(height=320, showlegend=False, margin=dict(l=8, r=8, t=16, b=12),
                         xaxis=dict(visible=False, range=[-1.38, 1.38]), yaxis=dict(visible=False, range=[-1.12, 1.12]))
    return figura


def mapa_comunicaciones(comunicaciones):
    seccion("Mapa lógico de comunicaciones", "Los enlaces representan registros observados entre direcciones. El gráfico no describe la topología física.", icon="red")
    figura = figura_comunicaciones(comunicaciones)
    if figura is None:
        vacio("Sin relaciones para el mapa", "Se requieren registros con una dirección de origen y otra de destino.")
        return
    st.plotly_chart(figura, key="monitor_mapa", width="stretch",
                    config={"displaylogo": False, "scrollZoom": False})
    st.caption("Hasta 14 pares. Un enlace más grueso representa más registros. Su punto central muestra el desglose por dirección y protocolo, disponible también en la tabla.")
