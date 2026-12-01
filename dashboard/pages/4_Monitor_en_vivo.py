import sys
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parents[2]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from simulator.monitor_vivo import REGISTRO, leer_trafico, resumir_trafico
from simulator.alertas_vivo import REGISTRO_IDS, leer_alertas, resumir_alertas
from dashboard.ui import iniciar_pagina, contexto, tabla_datos, grafico_barras, vacio, sensores, actividad_temporal
from dashboard.navigation import contexto_sesion, opciones_sesion
from evaluation.traffic import filtrar_registros, comunicaciones, fechas_locales, eventos_a_monitor

iniciar_pagina('Monitor de tráfico', 'Paquetes locales, registros históricos y simulaciones con procedencia explícita.', 'Observación defensiva')
fuente = st.selectbox('Fuente del monitor', ['Fuente local del sensor', 'Sesión almacenada'])
sesion = None
sinteticos = False
trafico_guardado, alertas_guardadas = [], []
if fuente == 'Sesión almacenada':
    from dashboard.workspace import abrir_almacen, selector
    from evaluation.service import eventos_sesion_recientes
    store = abrir_almacen()
    if store is None:
        st.stop()
    sesion = selector(store)
    if sesion is None:
        st.stop()
    if not sesion['ids']:
        vacio('La sesión no tiene registros', 'Ejecuta una simulación o vincula evidencia histórica desde Inventario IoT.')
        opciones_sesion('monitor_sin_registros')
        st.stop()
    sinteticos = sesion['procedencia'] == 'sintetica'
    contexto('Sintéticos · registros fabricados' if sinteticos else 'Históricos · sesión almacenada',
             'Estos registros no acreditan una captura activa. Procedencia: ' + sesion['procedencia'])
else:
    contexto('Fuente local · actividad no verificada', 'Archivos de LAB_DIR/live. Pueden pertenecer a una sesión finalizada.')

st.caption('Captura activa verificada: no disponible. Esta interfaz no supervisa procesos; archivo reciente no significa sensor activo.')
with st.expander('Opciones avanzadas de visualización'):
    limite = st.select_slider('Ventana de paquetes recientes', options=[100, 250, 500, 1000], value=500)
    zona = st.selectbox('Zona horaria de tcpdump', ['America/Santo_Domingo', 'UTC'], disabled=sesion is not None,
                        help='Selecciona la zona configurada en el sensor; tcpdump no incluye desplazamiento.')
actualizar = st.toggle('Actualización automática', value=fuente == 'Fuente local del sensor')
st.button('Actualizar ahora')
columnas = st.columns(2)
ip = columnas[0].text_input('Filtrar por IP de origen o destino', placeholder='IP completa o fragmento')
protocolo = columnas[1].selectbox('Filtrar por protocolo', ['Todos', 'TCP', 'UDP', 'ICMP', 'Otro'])
registros_reales = sesion['procedencia'] == 'real' if sesion else st.checkbox(
    'Confirmo que los archivos de esta fuente contienen registros reales',
    help='La declaración de procedencia no verifica que la captura siga activa.',
)

@st.fragment(run_every=2 if actualizar else None)
def vista_monitor():
    global trafico_guardado, alertas_guardadas
    if sesion:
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
    resumen_tab, trafico_tab, comunicaciones_tab, alertas_tab = st.tabs(['Resumen', 'Tráfico', 'Comunicaciones', 'Alertas IDS'])
    with resumen_tab:
        if sesion is None:
            sensores([('Tcpdump', REGISTRO), ('Suricata', REGISTRO_IDS)])
        else:
            contexto('Evidencia almacenada', 'No se ha consultado el estado de ningún sensor para esta vista.')
        monitor(trafico_tab, comunicaciones_tab)
    with alertas_tab:
        st.header('Alertas IDS sintéticas' if sinteticos else 'Alertas de seguridad IDS')
        mostrar_alertas()


def monitor(trafico_tab, comunicaciones_tab):
    st.caption('Última actualización de esta vista: ' + datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds'))
    try:
        rows = trafico_guardado[-limite:] if sesion else leer_trafico(limite)
    except (OSError, ValueError, TypeError, AttributeError):
        st.error('No se pudo leer el tráfico. Revisa LAB_DIR, permisos y formato de la fuente.')
        return
    if sesion is None and not REGISTRO.exists():
        vacio('No hay archivo local de tráfico', 'Consulta una sesión sintética para la demo o inicia un sensor en Kali únicamente en laboratorio autorizado.')
        return
    rows = filtrar_registros(rows, ip, protocolo)
    resumen = resumir_trafico(rows)
    c1, c2, c3 = st.columns(3)
    c1.metric('Registros sintéticos' if sinteticos else 'Registros observados' if sesion else 'Paquetes observados', resumen['paquetes'])
    c2.metric('Direcciones observadas', resumen['direcciones'])
    c3.metric('Protocolos', len(resumen['protocolos']))
    if not rows:
        vacio('Sin registros para los filtros actuales', 'Amplía los filtros. Un archivo vacío o sin coincidencias no prueba ausencia de riesgos.')
        return
    if registros_reales or sinteticos:
        temporales = rows if sesion else fechas_locales(rows, zona)
        actividad_temporal(temporales, reales=registros_reales, sinteticos=sinteticos, clave='actividad_trafico', zona=zona)
    else:
        st.caption('La actividad temporal se habilita al declarar registros reales o seleccionar una sesión sintética etiquetada.')
    izquierda, derecha = st.columns(2)
    with izquierda:
        st.subheader('Distribución por protocolos')
        grafico_barras(pd.DataFrame(resumen['protocolos'].items(), columns=['Protocolo', 'Registros']).set_index('Protocolo'))
    with derecha:
        st.subheader('Actividad por origen')
        grafico_barras(pd.DataFrame(resumen['origenes'].items(), columns=['Origen', 'Registros']).set_index('Origen'))
    with comunicaciones_tab:
        st.subheader('Comunicaciones entre dispositivos')
        tabla_datos(comunicaciones(rows))
        st.caption('Relaciones observadas en la ventana filtrada; no implican conexión autorizada ni vulnerabilidad.')
    with trafico_tab:
        st.subheader('Registros sintéticos observados' if sinteticos else 'Registros históricos' if sesion else 'Paquetes observados')
        datos = pd.DataFrame(list(reversed(rows)))
        tabla_datos(datos, height=350)
        st.download_button('Descargar metadatos CSV', datos.to_csv(index=False), file_name='trafico_reciente.csv', mime='text/csv')

def mostrar_alertas():
    if sesion is None and not REGISTRO_IDS.is_file():
        st.info('No existe un registro IDS local disponible. No se ha comprobado el proceso Suricata.')
        return
    try:
        alertas = alertas_guardadas[-limite:] if sesion else leer_alertas(limite)
        alertas = filtrar_registros(alertas, ip, protocolo)
    except (OSError, ValueError, TypeError, AttributeError):
        st.error('No se pudo leer EVE JSON. Revisa permisos y formato del registro IDS.')
        return
    resumen = resumir_alertas(alertas)
    c1, c2, c3 = st.columns(3)
    c1.metric('Alertas de la ventana', resumen['total'])
    c2.metric('Severidad alta', resumen['por_severidad'].get('1', 0))
    c3.metric('Severidad media', resumen['por_severidad'].get('2', 0))
    if not alertas:
        vacio('Sin alertas en la selección', 'Esto no acredita ausencia de amenazas ni funcionamiento del sensor.')
        return
    actividad_temporal(alertas, reales=registros_reales, sinteticos=sinteticos, campo='fecha', clave='actividad_ids_vivo')
    st.subheader('Distribución de alertas')
    grafico_barras(pd.DataFrame(resumen['por_firma'].items(), columns=['Firma', 'Cantidad']).set_index('Firma'))
    datos = pd.DataFrame(list(reversed(alertas)))
    tabla_datos(datos)
    st.download_button('Descargar alertas CSV', datos.to_csv(index=False), file_name='alertas_ids.csv', mime='text/csv')
    st.caption('Las alertas son indicios sin confirmación. Las sintéticas son fabricadas; las históricas no acreditan actividad actual.')

vista_monitor()
st.caption('Refresco de archivos locales cada 2 segundos cuando está habilitado. Los filtros se aplican a la ventana leída, no al total de la red.')
st.warning('El adaptador puente no garantiza visibilidad de todas las comunicaciones de la subred.')
