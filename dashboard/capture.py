"""Controles Streamlit; ninguna operación privilegiada ocurre en este proceso."""
import ipaddress
import json
import sqlite3
import uuid
import math

import streamlit as st

from dashboard.ui import contexto, indicadores, tabla_datos, AZUL, estado_monitor, chips, seccion
from sensor import client
from sensor.controller import ACTIVOS
from sensor.policy import identificador


def estado_error(error):
    """Clasifica causas comprobables, sin inferir permisos a partir de mensajes genéricos."""
    causa = error.__cause__ or error
    if isinstance(causa, PermissionError):
        return "sin_permisos"
    if isinstance(error, ValueError) and str(error) == "Usuario no autorizado para este sensor.":
        return "sin_permisos"  # Denegación explícita del UID en la API local existente.
    if isinstance(causa, TimeoutError):
        return "sin_respuesta"
    return "error" if isinstance(error, ValueError) else "no_disponible"


def consultar(op="status", params=None, *, con_estado=False):
    try:
        return client.request(op, params), None
    except (client.SensorUnavailable, ValueError, TypeError, KeyError) as error:
        return None, (estado_error(error), str(error)) if con_estado else str(error)


def estado_presentado(status):
    """Timeout de captura solo cuando el controlador informa finalización y plazo cumplido."""
    duracion, transcurrido = status.get("duration"), status.get("elapsed_seconds")
    if (status.get("state") == "finalizado" and status.get("ended_utc")
            and type(duracion) in (int, float) and type(transcurrido) in (int, float)
            and math.isfinite(duracion) and math.isfinite(transcurrido) and duracion > 0 and transcurrido >= duracion):
        return "timeout"
    return status["state"]


def segundos(valor):
    return f"{valor:g} s" if type(valor) in (int, float) and math.isfinite(valor) and valor >= 0 else "N/D"


def estado_breve():
    """Presenta el estado reportado por el controlador local al cargar el Dashboard."""
    status, fallo = consultar(con_estado=True)
    estados = {
        "activo": ("Captura activa", "success"),
        "iniciando": ("Captura iniciando", "info"),
        "deteniendo": ("Captura deteniéndose", "warning"),
        "detenido": ("Captura detenida", "neutral"),
        "finalizado": ("Captura finalizada", "neutral"),
        "timeout": ("Plazo de captura cumplido", "neutral"),
        "error": ("Error en la captura", "error"),
    }
    if status and "state" in status:
        return estados.get(estado_presentado(status), ("Captura sin verificar", "neutral"))
    if fallo and fallo[0] == "sin_permisos":
        return "Sensor · sin permisos", "warning"
    if fallo and fallo[0] == "sin_respuesta":
        return "Sensor · sin respuesta", "warning"
    return "Captura sin verificar", "neutral"


def mostrar_estado(status):
    estado_monitor(estado_presentado(status), f"Interfaz {status.get('interface', '—')} · Alcance {status.get('scope', '—')}")
    if status.get("capture_id"):
        counters = status.get("counters", {})
        chips([("IP del sensor: " + str(status.get("source_ip", "no informada")), "info"),
               ("Duración autorizada: " + segundos(status.get("duration")), "neutral")])
        transcurrido, duracion = status.get("elapsed_seconds"), status.get("duration")
        if (type(transcurrido) in (int, float) and type(duracion) in (int, float)
                and math.isfinite(transcurrido) and math.isfinite(duracion) and duracion > 0):
            st.progress(max(0., min(1., transcurrido / duracion)), text=f"Tiempo observado: {segundos(transcurrido)} / {segundos(duracion)} autorizados")
        indicadores([("Transcurrido", segundos(status.get('elapsed_seconds')), "Reloj del supervisor", AZUL),
                     ("Restante", segundos(status.get('remaining_seconds')), "Plazo máximo; detener no espera el plazo", AZUL),
                     ("Capturados", counters.get("capturados_tcpdump") if counters.get("capturados_tcpdump") is not None else "N/D", "Informado por tcpdump", AZUL),
                     ("Decodificados", counters.get("decodificados_suricata") if counters.get("decodificados_suricata") is not None else "N/D", "decoder.pkts de Suricata", AZUL),
                     ("Descartados", counters.get("descartados_kernel_tcpdump") if counters.get("descartados_kernel_tcpdump") is not None else "N/D", "Descartes de kernel informados por tcpdump", AZUL)])
        procesos = status.get("processes", {})
        chips([(n + (" · en ejecución" if p["running"] and p["ready"] else " · esperando" if p["running"] else " · detenido"),
                "success" if p["running"] and p["ready"] else "info" if p["running"] else "neutral")
               for n, p in procesos.items()])
        ultimas = [f"{n} · {fecha}" for n, fecha in status.get("log_updates", {}).items() if fecha]
        if ultimas:
            st.caption("Última escritura (UTC) · " + "  |  ".join(ultimas))
        with st.expander("Procesos, registros y trazabilidad de la captura"):
            tabla_datos([{"Sensor": n, "Proceso vivo": p["running"], "Inicio confirmado": p["ready"],
                          "Código de salida": p["exit_code"], "Última escritura (UTC)": status.get("log_updates", {}).get(n)}
                         for n, p in status.get("processes", {}).items()])
            st.caption("Sesión " + status["session_id"] + " · Captura " + status["capture_id"] + " · Consulta UTC: " + status["updated_utc"])
        st.caption("Los contadores tienen distintos orígenes; N/D no significa cero. No acreditan cobertura de toda la red.")
        if status.get("error"):
            st.error(status["error"])


def controles():
    info, error = consultar("info", con_estado=True)
    if info is None:
        st.session_state.pop("monitor_estado_verificado", None)
        estado_monitor(error[0], "El análisis de archivos y la demostración offline continúan disponibles. No se ha verificado una captura activa.")
        with st.expander("Control del sensor no disponible · preparación en Kali"):
            st.info(error[1])
            st.markdown("Un administrador debe preparar el servicio local restringido descrito en **docs/SENSOR_WEB.md**. "
                        "No ejecutes Streamlit como root ni configures sudo general. Puedes seguir consultando archivos y simulaciones.")
        return None
    from dashboard.workspace import abrir_almacen, accion
    estado = info["status"]
    # Estado siempre visible, separado de la preparación; refresco sin reconstruir filtros.
    @st.fragment(run_every=2)
    def estado_actual():
        actual, err = consultar(con_estado=True)
        st.session_state["monitor_estado_verificado"] = actual
        if actual:
            mostrar_estado(actual)
            if actual["state"] in ACTIVOS:
                if st.button("Detener monitoreo", key="detener_captura", type="primary", icon=":material/stop_circle:"):
                    _, fallo = consultar("stop", {"session_id": actual["session_id"], "capture_id": actual["capture_id"]})
                    if fallo:
                        st.error(fallo)
                    else:
                        st.rerun()
            else:
                st.button("Detener monitoreo", key="detener_captura", disabled=True, icon=":material/stop_circle:")
                if estado["state"] in ACTIVOS:
                    st.rerun()
        else:
            estado_monitor(err[0], "El estado de la captura no se ha podido confirmar. No vuelvas a iniciar sin revisarlo.")
            st.warning(err[1])
    estado_actual()
    with st.expander("Preparar e iniciar captura autorizada", expanded=estado["state"] not in ACTIVOS):
        store = abrir_almacen()
        if store is None:
            return estado
        sesiones = [s for s in store.list() if s["modalidad"] == "campo"]
        if not sesiones:
            st.info("Crea una sesión de campo antes de autorizar una captura real.")
            if st.button("Preparar sesión de campo"):
                st.switch_page("sessions.py")
            return estado
        ids = [s["id"] for s in sesiones]
        active = st.session_state.get("sesion_activa")
        def seleccionar():
            st.session_state["sesion_activa"] = st.session_state["captura_sesion"]
        # Seguir la selección central al volver desde otro módulo, también desde una demo.
        st.session_state["captura_sesion"] = active if active in ids else None
        sid = st.selectbox("Sesión de campo para capturar", ids, key="captura_sesion", index=None, on_change=seleccionar,
                           placeholder="Selecciona una sesión de campo", format_func=lambda v: next(f"{s['entorno']} · {v[:8]}" for s in sesiones if s["id"] == v))
        if sid and estado.get("session_id") == sid and estado["state"] in ("detenido", "finalizado", "error") and estado.get("ended_utc"):
            if st.button("Guardar registros finalizados en la sesión"):
                if accion(client.importar_finalizada, store, sid, estado):
                    st.rerun()
            st.caption("Verifica el manifiesto y copia EVE al almacén con SHA-256. Los originales del sensor permanecen intactos.")
        disponibles = [i for i in info["interfaces"] if i["up"] and i["addresses"]]
        if not disponibles or sid is None:
            st.info("Selecciona una sesión. El servicio solo ofrece interfaces activas e IP autorizadas por el administrador.")
            return estado
        sesion = store.get(sid)
        if sesion.get("captura_inicio_pendiente"):
            st.warning("La respuesta al inicio no se confirmó. No repitas el inicio: el sensor podría estar capturando.")
            if st.button("Resolver solicitud de captura pendiente"):
                if accion(client.resolver_inicio, store, sid):
                    st.rerun()
            return estado
        seccion("Preparar captura", "Define qué observar antes de confirmar el inicio.", icon="red")
        columnas = st.columns(2)
        interfaz = columnas[0].selectbox("Interfaz de captura", [i["name"] for i in disponibles])
        limites = next(i for i in disponibles if i["name"] == interfaz)
        ip = columnas[1].selectbox("IP local del sensor", limites["addresses"], index=limites["addresses"].index(sesion["alcance"]["sensor"]) if sesion["alcance"]["sensor"] in limites["addresses"] else 0)
        redes = [r for r in limites["networks"] if ipaddress.IPv4Network(r).overlaps(ipaddress.IPv4Network(sesion["alcance"]["subred"]))]
        st.caption("Redes permitidas por el administrador: " + ", ".join(redes))
        # La clave cambia con sesión/interfaz; nunca arrastrar una autorización anterior a otro alcance.
        scope = columnas[0].text_input("Alcance de captura autorizado (CIDR IPv4)", value=sesion["alcance"]["subred"], key=f"capture_scope_{sid}_{interfaz}")
        duracion = columnas[1].number_input("Duración máxima (segundos)", min_value=1, max_value=info["max_duration"], value=min(120, info["max_duration"]), step=1)
        st.caption("Solo tráfico IPv4 que involucre el alcance indicado. Captura pasiva, sin modo promiscuo; no envía tráfico ni registros a servicios externos.")
        firma = json.dumps([sid, interfaz, ip, scope, duracion])
        import hashlib
        confirmar = st.checkbox("Autorizo expresamente esta captura, interfaz, IP, alcance y duración", key="confirm_capture_" + hashlib.sha256(firma.encode()).hexdigest())
        if st.button("Iniciar monitoreo", type="primary", icon=":material/play_circle:", disabled=not confirmar or estado["state"] in ACTIVOS or sesion["estado"] == "ejecutando"):
            try:
                red = ipaddress.IPv4Network(scope, strict=True)
                if not red.subnet_of(ipaddress.IPv4Network(sesion["alcance"]["subred"])) or ip != sesion["alcance"]["sensor"]:
                    raise ValueError("El alcance y la IP deben corresponder a la sesión de campo; corrige su configuración antes de capturar.")
                params = {"session_id": sid, "request_id": str(uuid.uuid4()), "interface": interfaz, "source_ip": ip,
                          "scope": str(red), "duration": duracion, "confirmed": True, "promiscuous": False}
                nueva = client.iniciar_sesion(store, sid, params)
                if nueva is None:
                    st.warning("Respuesta no confirmada. Se guardó una solicitud pendiente; consulta el estado y resuélvela antes de ejecutar pruebas.")
                elif nueva["state"] == "error":
                    st.error(nueva.get("error", "Error de inicio."))
                else:
                    st.session_state["sesion_activa"] = sid
                    st.rerun()
            except sqlite3.Error:
                st.error("No se pudo guardar la asociación de sesión. Comprueba el estado del sensor antes de volver a iniciar; puedes detenerlo desde esta vista.")
            except (client.SensorUnavailable, ValueError, TypeError, KeyError) as error:
                st.error(str(error))
    return estado


def estado_sidebar():
    """Consulta pequeña y local en todas las páginas; no conserva un estado activo obsoleto."""
    import platform
    if platform.system() != "Linux":
        return
    with st.sidebar:
        @st.fragment(run_every=2)
        def mostrar():
            estado, error = consultar()
            if estado and estado.get("capture_id"):
                st.caption(f"Captura: {estado['state']} · {estado['elapsed_seconds']:g} s transcurridos · {estado['remaining_seconds']:g} s restantes")
                st.caption("Sesión " + estado["session_id"])
                for nombre, p in estado.get("processes", {}).items():
                    st.caption(nombre + (": proceso vivo" if p["running"] else ": detenido"))
                st.page_link("pages/4_Monitor_en_vivo.py", label="Controlar captura")
            elif error:
                st.caption("Sensor no verificado · control local no disponible")
        mostrar()
