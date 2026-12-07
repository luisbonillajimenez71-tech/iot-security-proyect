import sys
from pathlib import Path
from datetime import datetime, timezone
import sqlite3

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from simulator.monitor_vivo import REGISTRO, leer_trafico, resumir_trafico
from simulator.alertas_vivo import REGISTRO_IDS, leer_alertas, resumir_alertas
from dashboard.ui import (iniciar_pagina, contexto, tabla_datos, vacio, sensores, actividad_temporal,
                          indicadores, grafico_dona, grafico_ranking, AZUL, COLORES, seccion, chips, consola_eventos,
                          aviso, panel_acciones, superficie, paquetes_por_segundo)
from dashboard.navigation import opciones_sesion
from dashboard.demo_ui import sesion_demo
from dashboard.filters import Filtros
from dashboard.replay_ui import preparar_reproduccion, registros_reproducidos
from dashboard.communications import mapa_comunicaciones
from evaluation.traffic import filtrar_registros, comunicaciones, fechas_locales, eventos_a_monitor
from dashboard.capture import controles
from sensor.client import archivo_captura

demo = sesion_demo()
captura = None
if demo:
    with st.container(key='monitor_demo_cabecera', horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
        iniciar_pagina('Monitoreo simulado', 'Línea de tiempo, comunicaciones y alertas de una ejecución sintética.')
        filtros_demo = st.popover('Filtros de tráfico', icon=':material/tune:')
    aviso('Simulación · solo registros sintéticos',
          'Esta reproducción no genera tráfico de red ni ejecuta Suricata, Zeek o tcpdump.', tono='warning')
    fuente = 'Reproducción sintética'
else:
    iniciar_pagina('Monitor en vivo', 'Control de captura, tráfico observado y alertas IDS.')
    with st.container(key='monitor_control'):
        seccion('Consola del sensor', icon='escudo')
        captura = controles()
    seccion('Explorar registros', icon='red')
    fuente_col, sesion_col = st.columns([1, 2], vertical_alignment='bottom')
    opciones_fuente = ['Fuente local del sensor', 'Sesión almacenada']
    selector_fuente = Filtros('monitor')
    fuente = fuente_col.selectbox('Fuente del monitor', opciones_fuente,
        index=selector_fuente.indice('fuente', opciones_fuente), **selector_fuente.widget('fuente'))
sesion = None
pista = None
sinteticos = False
trafico_guardado, alertas_guardadas = [], []
if demo or fuente == 'Sesión almacenada':
    from dashboard.workspace import abrir_almacen, selector
    from evaluation.service import eventos_sesion_recientes
    store = abrir_almacen()
    if store is None:
        st.stop()
    if demo:
        try:
            sesion = store.get(demo)
            pista = preparar_reproduccion(store, sesion)
        except (ValueError, OSError, sqlite3.Error) as error:
            st.error(str(error))
            st.stop()
        if pista is None:
            st.stop()
    else:
        with sesion_col:
            sesion = selector(store, mostrar_contexto=False)
    if sesion is None:
        st.stop()
    if not sesion['ids']:
        vacio('La sesión no tiene registros', 'Ejecuta una simulación o vincula evidencia histórica desde Inventario IoT.')
        opciones_sesion('monitor_sin_registros')
        st.stop()
    sinteticos = sesion['procedencia'] == 'sintetica'
captura_id = captura.get('capture_id') if captura else None
registros_reales = sesion['procedencia'] == 'real' if sesion else True if captura_id else sesion_col.checkbox(
    'Confirmo que los archivos de esta fuente contienen registros reales',
    help='La declaración de procedencia no verifica que la captura siga activa.',
)


ambito = f'demo_{demo}' if demo else f'sesion_{sesion["id"]}' if sesion else 'local'
filtros = Filtros(f'monitor_{ambito}')
protocolos = ['Todos', 'TCP', 'UDP', 'ICMP', 'Otro']

with filtros_demo if pista else st.container(key='monitor_filtros'):
    columnas = [st.container(), st.container()] if pista else st.columns(2)
    ip = columnas[0].text_input('Filtrar por IP de origen o destino', value=filtros.valor('ip', ''),
        placeholder='IP completa o fragmento', **filtros.widget('ip'))
    protocolo = columnas[1].selectbox('Filtrar por protocolo', protocolos,
        index=filtros.indice('protocolo', protocolos), **filtros.widget('protocolo'))
    limpiar = {'on_click': filtros.limpiar, 'kwargs': {'ip': '', 'protocolo': 'Todos'}}
    if pista:
        st.button('Limpiar filtros', icon=':material/filter_alt_off:', width='stretch', **limpiar)
        actualizar, limite, zona = False, len(pista.eventos), 'America/Santo_Domingo'
    else:
        with st.container(key='monitor_barra'):
            barra = st.columns([2, 1, 1, 1], vertical_alignment='center')
            actualizar = barra[0].toggle('Actualización automática', value=fuente == 'Fuente local del sensor')
            barra[1].button('Actualizar ahora', icon=':material/refresh:', width='stretch')
            barra[2].button('Limpiar filtros', icon=':material/filter_alt_off:', width='stretch',
                            help='Restablece IP y protocolo. Los registros y la captura se conservan.', **limpiar)
            with barra[3].popover('Opciones de vista', width='stretch'):
                limite = st.select_slider('Ventana de paquetes recientes', options=[100, 250, 500, 1000], value=500)
                zonas = ['UTC', 'America/Santo_Domingo'] if captura_id else ['America/Santo_Domingo', 'UTC']
                zona = st.selectbox('Zona horaria de tcpdump', zonas, disabled=sesion is not None or bool(captura_id),
                                    help='Selecciona la zona configurada en el sensor; tcpdump no incluye desplazamiento.')

if pista and (ip or protocolo != 'Todos'):
    st.caption(f'Filtros activos · IP: {ip or "todas"} · Protocolo: {protocolo}')


def procedencia_vista():
    if sesion:
        if sinteticos:
            return 'Histórico sintético · sesión almacenada', 'warning'
        if registros_reales:
            return 'Histórico real · sesión almacenada', 'info'
        return 'Histórico · procedencia sin verificar', 'neutral'
    estado = st.session_state.get('monitor_estado_verificado') or {}
    if captura_id and estado.get('capture_id') == captura_id:
        if estado.get('state') == 'activo':
            return 'Captura activa verificada', 'success'
        if estado.get('ended_utc'):
            return 'Histórico de captura controlada', 'info'
        return 'Captura controlada · en transición', 'neutral'
    if captura_id:
        return 'Registros de captura controlada · estado sin verificar', 'neutral'
    if registros_reales:
        return 'Registros locales reales · actividad sin verificar', 'info'
    return 'Archivos locales · procedencia sin verificar', 'neutral'


cadencia = 0.75 if pista and st.session_state['demo_cursor'].inicio is not None else 2 if actualizar else None


@st.fragment(run_every=cadencia)
def vista_monitor():
    global trafico_guardado, alertas_guardadas, ruta_trafico, ruta_ids
    ruta_trafico, ruta_ids = REGISTRO, REGISTRO_IDS
    if sesion is None and captura_id:
        # Siempre el ID al que apunta esta vista; no saltar silenciosamente a una captura de otra sesión.
        ruta_trafico = archivo_captura(captura_id, 'trafico.log')
        ruta_ids = archivo_captura(captura_id, 'suricata/eve.json')
    if pista:
        trafico_guardado, alertas_guardadas = eventos_a_monitor(registros_reproducidos(pista))
    elif sesion:
        # La revisión de la sesión se consulta en cada refresco, sin cargar blobs completos.
        try:
            actual = store.get(sesion['id'])
            events, avisos = eventos_sesion_recientes(store, actual)
            trafico_guardado, alertas_guardadas = eventos_a_monitor(events)
            if avisos:
                with st.expander('Avisos de lectura de la ventana histórica'):
                    st.write(list(dict.fromkeys(avisos)))
        except (ValueError, OSError, TypeError):
            st.error('No se pudo actualizar la evidencia de la sesión.')
            return
    if not pista:
        chips([procedencia_vista(), (f'Ventana · hasta {limite} registros', 'neutral'),
               ('Última lectura UTC · ' + datetime.now(timezone.utc).strftime('%d/%m %H:%M:%S'), 'neutral')])
    resumen_tab, trafico_tab, comunicaciones_tab, alertas_tab = st.tabs(
        ['Resumen', 'Tráfico', 'Comunicaciones', 'Alertas IDS'], key='monitor_vista', on_change='rerun')
    with resumen_tab:
        monitor(trafico_tab, comunicaciones_tab)
        if not pista:
            with st.expander('Archivos de la fuente y última escritura'):
                if sesion is None:
                    sensores([('Tcpdump', ruta_trafico), ('Suricata', ruta_ids)])
                else:
                    contexto('Evidencia almacenada', 'No se ha consultado el estado de ningún sensor para esta vista.')
    with alertas_tab:
        seccion('Alertas IDS sintéticas' if sinteticos else 'Alertas de seguridad IDS',
                'Firmas y severidades de la ventana filtrada.', icon='escudo')
        mostrar_alertas()


def monitor(trafico_tab, comunicaciones_tab):
    try:
        rows = trafico_guardado[-limite:] if sesion else leer_trafico(limite, ruta=ruta_trafico) if ruta_trafico != REGISTRO else leer_trafico(limite)
    except (OSError, ValueError, TypeError, AttributeError):
        st.error('No se pudo leer el tráfico. Revisa LAB_DIR, permisos y formato de la fuente.')
        return
    if sesion is None and not ruta_trafico.exists():
        vacio_trafico(trafico_tab, comunicaciones_tab, 'Esperando registros de tráfico',
                      'No hay archivo de paquetes en esta fuente. Selecciona una sesión almacenada o prepara el sensor autorizado; no se simula una captura activa.')
        return
    if pista and not rows:
        vacio_trafico(trafico_tab, comunicaciones_tab, 'Reproducción preparada',
                      'Pulsa Reproducir para incorporar los registros a la vista en orden cronológico.')
        return
    rows = filtrar_registros(rows, ip, protocolo)
    resumen = resumir_trafico(rows)
    indicadores([('Registros reproducidos' if pista else 'Registros sintéticos' if sinteticos else 'Registros observados' if sesion else 'Paquetes observados',
                  resumen['paquetes'], 'Tras aplicar los filtros', AZUL),
                 ('Direcciones observadas', resumen['direcciones'], 'Origen y destino', AZUL),
                 ('Protocolos', len(resumen['protocolos']), 'Protocolos presentes en la ventana', AZUL)], destacado=not pista)
    if not rows:
        vacio_trafico(trafico_tab, comunicaciones_tab, 'Sin registros para los filtros actuales',
                      'Pulsa Limpiar filtros o amplía la ventana. No tener coincidencias no prueba ausencia de riesgos.')
        return
    with superficie('monitor_analisis'):
        tiempo, protocolos = st.columns([1.65, 1], gap='medium')
        with tiempo:
            if registros_reales or sinteticos:
                temporales = rows if sesion else fechas_locales(rows, zona)
                if sesion:
                    actividad_temporal(temporales, reales=registros_reales, sinteticos=sinteticos,
                                       clave='actividad_trafico', zona=zona, compacto=True)
                else:
                    paquetes_por_segundo(temporales, compacto=True)
            else:
                aviso('Procedencia pendiente para la serie temporal',
                      'Declara registros reales o selecciona una sesión sintética para ver su actividad temporal.', tono='neutral')
        with protocolos:
            seccion('Distribución por protocolos', icon='red')
            grafico_dona(resumen['protocolos'], clave='monitor_protocolos', compacto=True)
    with st.expander('Actividad por dirección de origen'):
        grafico_ranking(resumen['origenes'], clave='monitor_origenes')
    with comunicaciones_tab:
        pares = comunicaciones(rows)
        with superficie('comunicaciones'):
            mapa_comunicaciones(pares)
        seccion('Pares observados', icon='red')
        tabla_datos(pares, height=280)
        st.caption('Relaciones observadas en la ventana filtrada; no implican conexión autorizada ni vulnerabilidad.')
    with trafico_tab:
        seccion('Registros sintéticos' if sinteticos else 'Registros históricos' if sesion else 'Paquetes observados', icon='red')
        datos = pd.DataFrame(list(reversed(rows)))
        vista = st.radio('Presentación del tráfico', ['Tabla', 'Consola'], horizontal=True, key='monitor_presentacion')
        if vista == 'Tabla':
            tabla_datos(datos, height=350)
        else:
            consola_eventos(datos.head(20).to_string(index=False),
                            'Metadatos sintéticos' if sinteticos else 'Metadatos históricos' if sesion else 'Metadatos de paquetes', min(len(datos), 20))
            st.caption('Hasta 20 registros de la ventana filtrada. Solo lectura; no ejecuta comandos ni modifica el archivo original.')
        st.download_button('Descargar metadatos CSV', datos.to_csv(index=False), file_name='trafico_reciente.csv', mime='text/csv')

def vacio_trafico(trafico_tab, comunicaciones_tab, titulo, mensaje):
    vacio(titulo, mensaje)
    with trafico_tab:
        vacio('La vista de tráfico está en espera', mensaje)
    with comunicaciones_tab:
        vacio('Sin comunicaciones que mostrar', 'Las relaciones aparecerán cuando existan registros que coincidan con la selección.')


def mostrar_alertas():
    if sesion is None and not ruta_ids.is_file():
        vacio('Sin registros IDS en esta fuente', 'No se encontró EVE local. Esto no determina el estado de Suricata ni acredita ausencia de amenazas.')
        return
    try:
        alertas = alertas_guardadas[-limite:] if sesion else leer_alertas(limite, ruta=ruta_ids) if ruta_ids != REGISTRO_IDS else leer_alertas(limite)
        alertas = filtrar_registros(alertas, ip, protocolo)
    except (OSError, ValueError, TypeError, AttributeError):
        st.error('No se pudo leer EVE JSON. Revisa permisos y formato del registro IDS.')
        return
    resumen = resumir_alertas(alertas)
    indicadores([('Alertas de la ventana', resumen['total'], 'Indicios; requieren revisión', AZUL),
                 ('Severidad alta', resumen['por_severidad'].get('1', 0), 'Prioridad del registro IDS', COLORES['Alta']),
                 ('Severidad media', resumen['por_severidad'].get('2', 0), 'Prioridad del registro IDS', COLORES['Media'])])
    if not alertas:
        vacio('Sin alertas en la selección', 'Esto no acredita ausencia de amenazas ni funcionamiento del sensor.')
        return
    actividad_temporal(alertas, reales=registros_reales, sinteticos=sinteticos, campo='fecha', clave='actividad_ids_vivo')
    izquierda, derecha = st.columns(2)
    with izquierda:
        seccion('Severidad de las alertas', icon='escudo')
        nombres = {'1': 'Alta', '2': 'Media', '3': 'Baja'}
        conteos = {}
        for nivel, cantidad in resumen['por_severidad'].items():
            nombre = nombres.get(str(nivel), 'Sin clasificar')
            conteos[nombre] = conteos.get(nombre, 0) + cantidad
        grafico_dona(conteos, clave='monitor_severidad')
    with derecha:
        seccion('Alertas más frecuentes', icon='actividad')
        grafico_ranking(resumen['por_firma'], clave='monitor_firmas')
    datos = pd.DataFrame(list(reversed(alertas)))
    tabla_datos(datos)
    st.download_button('Descargar alertas CSV', datos.to_csv(index=False), file_name='alertas_ids.csv', mime='text/csv')
    st.caption('Las alertas son indicios sin confirmación. Las sintéticas son fabricadas; las históricas no acreditan actividad actual.')

vista_monitor()
if not pista:
    panel_acciones([('Explorar inventario', 'session_inventory.py', 'devices'), ('Consultar evidencias', 'evidence.py', 'folder_open')],
                   prefijo='monitor_continuar', titulo='Continuar la evaluación', detalle='Conserva la sesión seleccionada al cambiar de módulo.')
    st.caption('Refresco de archivos locales cada 2 segundos cuando está habilitado. Los filtros se aplican a la ventana leída, no al total de la red.')
    st.warning('El adaptador puente no garantiza visibilidad de todas las comunicaciones de la subred.')
