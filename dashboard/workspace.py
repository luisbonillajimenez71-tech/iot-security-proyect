"""Flujos integrados sobre sesiones persistentes, sin ejecución implícita de red."""
from collections import Counter
from html import escape
from pathlib import Path
import json
import sqlite3

import streamlit as st

from dashboard.ui import (AZUL, aviso, chips, contexto, grafico_ranking, indicadores, matriz_y_metricas,
                          panel, panel_acciones, seccion, superficie, tabla_datos, vacio)
from dashboard.navigation import contexto_sesion, opciones_sesion
from dashboard.demo_ui import (PESTANAS_EVIDENCIAS, PESTANAS_PRUEBAS, enfocar_pestana, etapa_demo,
                               sesion_demo)
from dashboard.filters import Filtros
from dashboard.ia import analisis_de_sesion, consultar, diagnostico_gemini
from evaluation.store import Store, json_bytes
from evaluation import service
from simulator.escenarios import ESCENARIOS, catalogo_visual
from simulator.planificador_campo import CATALOGO

ROOT = Path(__file__).resolve().parents[1]
MODALIDADES = {"sintetica": "Simulación sintética", "campo": "Evaluación de campo"}
PROCEDENCIAS = {"sintetica": ("Sintética", "warning"), "real": ("Registros reales", "info"),
                "sin_verificar": ("Sin verificar", "neutral")}


def abrir_almacen():
    try:
        store = Store()
        store.list()
        return store
    except (sqlite3.Error, OSError, ValueError):
        st.error("No se pudo abrir el almacén de sesiones. Revisa LAB_DIR y sus permisos en Configuración. "
                 "Si la base está dañada, conserva una copia y restaura un respaldo; no se reinicia ni se borra automáticamente.")
        return None


def selector(store, *, modalidad=None, mostrar_contexto=True, pagina_actual=None):
    demo = sesion_demo()
    sesiones = [s for s in store.list() if (modalidad is None or s["modalidad"] == modalidad)
                and (not demo or s["id"] == demo)]
    if not sesiones:
        vacio("No hay sesiones disponibles", "Crea una sesión desde Sesiones de evaluación para guardar alcance, resultados y evidencias.")
        opciones_sesion("selector_vacio")
        return None
    ids = [s["id"] for s in sesiones]
    active = st.session_state.get("sesion_activa")
    st.session_state["selector_sesion"] = active if active in ids else ids[0]
    def conservar():
        st.session_state["sesion_activa"] = st.session_state["selector_sesion"]
    sid = st.selectbox("Sesión de evaluación", ids, key="selector_sesion", on_change=conservar,
                       format_func=lambda v: next(f"{s['entorno']} · {MODALIDADES[s['modalidad']]} · {s['creada_utc'][:16]} · {v[:8]}" for s in sesiones if s["id"] == v))
    st.session_state["sesion_activa"] = sid
    s = store.get(sid)
    if mostrar_contexto:
        contexto_sesion(s, pagina_actual=pagina_actual)
    return s


def accion(func, *args, **kwargs):
    try:
        with st.spinner("Procesando la solicitud…"):
            result = func(*args, **kwargs)
        st.success("Operación completada.")
        return result
    except sqlite3.Error:
        st.error("No se pudo guardar o consultar la sesión. El almacén puede estar bloqueado, sin permisos o dañado. Revisa Configuración y vuelve a intentar.")
        return None
    except (ValueError, OSError, TypeError, KeyError) as error:
        st.error(str(error))
        return None


def sesiones():
    store = abrir_almacen()
    if store is None:
        return
    hay_sesiones = bool(store.list())
    seguimiento, creacion = st.tabs(["Seguimiento", "Nueva sesión"], default="Seguimiento" if hay_sesiones else "Nueva sesión")
    with creacion:
        seccion("Crear sesión de evaluación", "Agrupa los registros, el alcance y los resultados de una evaluación.", icon="sesion")
        modalidad = st.selectbox("Modalidad de la sesión", ["sintetica", "campo"],
                                format_func=MODALIDADES.__getitem__)
        if modalidad == "campo":
            aviso("Evaluación de campo", "Registra la IP asignada al evaluador. Cada destino se autoriza después en Pruebas de seguridad.")
        else:
            aviso("Simulación sintética", "Los escenarios generan registros ficticios sin contactar dispositivos.")
        with st.form("crear_sesion"):
            campos = st.columns(2) if modalidad == "campo" else [st.container()]
            entorno = campos[0].text_input("Entorno", value="Laboratorio", help="Nombre del entorno, independiente de la modalidad elegida.")
            direccion = campos[1].text_input("IP del evaluador / prefijo", placeholder="IP asignada y prefijo de red") if modalidad == "campo" else ""
            if st.form_submit_button("Crear sesión", type="primary"):
                def crear():
                    subred, sensor = service.red_desde_evaluador(direccion) if modalidad == "campo" else ("", "")
                    return store.create(entorno, modalidad, subred, sensor)
                s = accion(crear)
                if s:
                    st.session_state["sesion_activa"] = s["id"]
                    st.caption("Abre Seguimiento para consultar la sesión y continuar la evaluación.")
    with seguimiento:
        seguimiento_sesion(store)


def seguimiento_sesion(store):
    s = selector(store)
    if not s:
        return
    indicadores([("Ejecuciones", len(s["runs"]), "Historial persistente", AZUL),
                 ("Dispositivos autorizados", len(s["alcance"]["destinos"]), "Solo alcance explícito", AZUL),
                 ("Evidencias", len(s["artifacts"]), "Con hash SHA-256", AZUL)])
    alcance = s["alcance"]
    if s["modalidad"] == "campo":
        seccion("Alcance registrado", "La autorización se valida de nuevo antes de ejecutar el plan.", icon="escudo")
        chips([(f"Subred · {alcance['subred'] or 'Sin configurar'}", "neutral"),
               (f"Evaluador · {alcance['sensor'] or 'Sin asignar'}", "neutral"),
               ("Destinos autorizados" if alcance["destinos"] else "Sin destinos autorizados", "info" if alcance["destinos"] else "warning")])
    if s["runs"]:
        seccion("Historial de ejecuciones", icon="actividad")
        tabla_datos([{"Ejecución": r["id"], "Estado": r["estado"].capitalize(),
                      "Inicio (UTC)": r.get("inicio_utc"), "Fin (UTC)": r.get("fin_utc"),
                      "Resultados": len(r.get("resultados", []))} for r in reversed(s["runs"])])
    with st.expander("Alcance y configuración avanzada"):
        st.json(s["alcance"])
        if s["modalidad"] == "campo" and s["estado"] != "ejecutando":
            sensor = st.text_input("IP del sensor de esta sesión", value=s["alcance"]["sensor"])
            if st.button("Guardar IP del sensor", disabled=sensor == s["alcance"]["sensor"]):
                accion(service.configurar_sensor, store, s["id"], sensor)
                st.caption("Si cambió el sensor, revisa y autoriza un nuevo plan antes de ejecutar.")
    if s["estado"] == "ejecutando":
        st.info("La sesión está en ejecución en otra vista, o fue interrumpida. Puedes seguir consultando el monitor en otra pestaña.")
        recuperar = st.checkbox("He comprobado que ninguna pestaña ni proceso continúa esta ejecución")
        if st.button("Marcar ejecución como interrumpida", disabled=not recuperar):
            accion(service.recuperar_interrumpida, store, s["id"])


def fuentes(store, s):
    if s["estado"] == "ejecutando":
        st.info("Las fuentes se mantienen fijas durante la ejecución.")
        return
    seccion("Vincular registros", "El inventario se genera al guardar una fuente compatible.", icon="archivo")
    from dashboard.pruebas_locales import listar_pruebas
    exports = listar_pruebas()
    procedencia = st.selectbox("Procedencia de la captura", ["sin_verificar", "real", "sintetica"],
                               index=["sin_verificar", "real", "sintetica"].index(s["procedencia"]),
                               format_func=lambda v: {"sin_verificar": "Sin verificar", "real": "Captura real autorizada", "sintetica": "Sintética"}[v])
    archivos_tab, local_tab, muestras_tab = st.tabs(["Archivos Suricata y Zeek", "Exportaciones locales", "Muestras sintéticas"])
    with archivos_tab:
        archivos = st.file_uploader("EVE y Zeek JSON (nombres originales permitidos)", type=["json"], accept_multiple_files=True)
        if st.button("Guardar logs e inventario", disabled=not archivos):
            if len({f.name for f in archivos}) != len(archivos):
                st.error("No se admiten nombres duplicados.")
            else:
                accion(service.vincular_logs, store, s["id"], {f.name: f.getvalue() for f in archivos}, procedencia)
    with local_tab:
        if exports:
            export = st.selectbox("Exportación local con manifiesto SHA-256", exports)
            if st.button("Vincular exportación y generar inventario"):
                accion(service.importar_exportacion, store, s["id"], export, procedencia)
        else:
            vacio("Sin exportaciones locales", "En LAB_DIR/export aparecerán los paquetes disponibles para importar.")
    with muestras_tab:
        st.caption("Registros ficticios para practicar el flujo de inventario.")
        if st.button("Cargar muestras sintéticas en esta sesión"):
            archivos = {n: (ROOT / "data/sample" / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}
            accion(service.vincular_logs, store, s["id"], archivos, "sintetica")
    if s["modalidad"] == "campo":
        with st.expander("Asociar EVE local a la correlación IDS"):
            confirmar = st.checkbox("Confirmo que el EVE local en vivo corresponde a esta sesión y a su alcance autorizado")
            if st.button("Asociar fuente IDS en vivo", disabled=not confirmar):
                accion(service.vincular_live, store, s["id"])
            st.caption("La asociación solo configura la correlación. Al finalizar cada lote se conserva una instantánea por IP, puerto e intervalo.")


def inventario():
    store = abrir_almacen()
    if store is None:
        return
    s = selector(store, pagina_actual="session_inventory.py")
    if not s:
        return
    if not s.get("demostracion"):
        with st.expander("Vincular registros e inventario", expanded=not s["inventario"]):
            fuentes(store, s)
    else:
        st.caption("Inventario de demostración · direcciones ficticias reservadas para documentación.")
    s = store.get(s["id"])
    if s["live"]:
        aviso("EVE local asociado", "La procedencia del inventario se muestra por separado. Consulta el controlador en Monitor para verificar si hay una captura.")
    origen, tono = PROCEDENCIAS.get(s.get("inventario_procedencia"), PROCEDENCIAS["sin_verificar"])
    origen_ids, tono_ids = PROCEDENCIAS.get(s["procedencia"], PROCEDENCIAS["sin_verificar"])
    chips([(f"Inventario · {origen}", tono), (f"Fuente IDS · {origen_ids}", tono_ids)])
    if s["inventario"]:
        equipos = s["inventario"]
        protocolos = sorted({p for d in equipos for p in d["protocolos"]})
        servicios = sorted({p for d in equipos for p in d["servicios_posibles"]})
        indicadores([("Direcciones observadas", len(equipos), "Inventario completo", AZUL),
                     ("Con alertas IDS", sum(d["alertas_ids"] > 0 for d in equipos), "Una alerta no confirma vulnerabilidad", AZUL),
                     ("Protocolos", len(protocolos), ", ".join(protocolos) or "Sin datos", AZUL),
                     ("Servicios posibles", len(servicios), "Inferidos por puerto; sin confirmación", AZUL)])
        with superficie("inventario_filtros"):
            cols = st.columns([1.4, 1, 1], vertical_alignment="bottom")
            filtros = Filtros(f"inventario_{'demo_' if sesion_demo() else ''}{s['id']}")
            buscar = cols[0].text_input("Buscar IP en inventario", value=filtros.valor("ip", ""),
                placeholder="Dirección completa o parcial", **filtros.widget("ip"))
            opciones = ["Todos", *protocolos]
            protocolo = cols[1].selectbox("Protocolo del inventario", opciones,
                index=filtros.indice("protocolo", opciones), **filtros.widget("protocolo"))
            filtrados = [d for d in equipos if buscar.strip() in d["ip"] and (protocolo == "Todos" or protocolo in d["protocolos"])]
            with cols[2].popover("Exportar inventario", icon=":material/download:", width="stretch"):
                exportar_inventario(s, filtrados)
        activos_tab, distribucion_tab = st.tabs(["Activos observados", "Distribución"])
        with activos_tab:
            if filtrados:
                with superficie("inventario_tabla"):
                    seccion("Direcciones registradas", f"{len(filtrados)} de {len(equipos)} en la selección.", icon="dispositivos")
                    tabla_datos(filtrados, height=345, column_order=["Dirección IP", "Protocolos", "Servicios posibles",
                                "Eventos", "Alertas IDS", "Comunicaciones", "Puertos de destino", "Firmas"])
            else:
                vacio("Sin coincidencias", "Prueba con otra IP o selecciona Todos los protocolos.")
            aviso("Activos por confirmar", "El inventario registra direcciones observadas. La confirmación de un dispositivo IoT y la autorización de pruebas requieren evidencia aparte.")
        with distribucion_tab:
            conteos = Counter(p for d in filtrados for p in d["protocolos"])
            seccion("Direcciones por protocolo", "Una misma dirección puede aparecer en varios protocolos.", icon="red")
            if conteos:
                grafico_ranking(conteos, clave="inventario_protocolos", unidad="Direcciones")
            else:
                vacio("Sin protocolos en esta vista", "Ajusta los filtros o vincula registros con metadatos de protocolo.")
            with st.expander("Servicios posibles de la selección"):
                seleccionados = sorted({p for d in filtrados for p in d["servicios_posibles"]})
                st.write(", ".join(seleccionados) or "Sin servicios inferidos")
    else:
        vacio("Sin inventario de sesión", "Vincula una exportación o logs originales para generarlo automáticamente.")
    panel_acciones([("Autorizar pruebas", "security_tests.py", "fact_check"), ("Consultar evidencias", "evidence.py", "folder_open")],
                   prefijo="inventario_acciones", titulo="Continuar con esta sesión")


def exportar_inventario(s, filtrados):
    st.caption("Las descargas respetan el filtro e incluyen los datos de la sesión.")
    datos, manifiesto = service.exportar_inventario(s, filtrados)
    st.caption("Fecha del inventario (UTC) · " + json.loads(datos["inventario.json"])["fecha_utc"])
    for nombre, contenido in datos.items():
        st.download_button("Descargar inventario " + nombre.rsplit(".", 1)[1].upper(), contenido,
                           file_name=nombre, mime="application/json" if nombre.endswith("json") else "text/csv", width="stretch")
    st.download_button("Descargar manifiesto SHA-256 del inventario", manifiesto, file_name="SHA256SUMS.txt", mime="text/plain", width="stretch")


def pruebas():
    store = abrir_almacen()
    if store is None:
        return
    s = selector(store, pagina_actual="security_tests.py")
    if not s:
        return
    sintetica = s["modalidad"] == "sintetica"
    chips([("Simulación sin conexiones", "warning")] if sintetica else
          [("Verificaciones de campo", "info"), (f"{len(s['alcance']['destinos'])} destinos autorizados", "neutral")])
    with st.container(key="pruebas_pasos"):
        enfocar_pestana("pruebas_vista")
        preparar, revisar, ejecutar, resultados_tab = st.tabs(
            PESTANAS_PRUEBAS, default=PESTANAS_PRUEBAS[-1] if s["estado"] == "ejecutando" else PESTANAS_PRUEBAS[0],
            key="pruebas_vista", on_change="rerun")
    if s["estado"] == "ejecutando":
        with preparar:
            aviso("Preparación en pausa", "El alcance y el plan se conservan mientras la ejecución está en curso.")
        with ejecutar:
            aviso("La sesión ya tiene una ejecución", "Puedes consultar el monitor mientras esperas.")
            st.button("Actualizar estado")
    else:
        with preparar:
            preparar_plan(store, s)
    actual = store.get(s["id"])
    with revisar:
        revisar_plan(actual)
    if actual["estado"] != "ejecutando":
        with ejecutar:
            ejecutar_plan(store, actual)
    with resultados_tab:
        resultados(store, store.get(s["id"]))
    if not sesion_demo():
        monitor_url = "/" + st.get_option("server.baseUrlPath").strip("/")
        st.link_button("Abrir monitor en otra pestaña", monitor_url.rstrip("/") + "/monitor", icon=":material/open_in_new:")


def preparar_plan(store, s):
    sid = s["id"]
    seccion("Preparar las pruebas", "Elige casos del catálogo y configura el alcance de evaluación.", icon="escudo")
    with st.expander("Catálogo defensivo · objetivo, expectativa y limitaciones"):
        tabla_datos(catalogo_visual(s["modalidad"]))
    if s["modalidad"] == "sintetica":
        st.caption("La simulación clasifica registros ficticios en el entorno local, sin conectarse a dispositivos.")
        manual, gemini = st.tabs(["Plan manual", "Plan con Gemini"])
        with manual:
            guardados = (s.get("plan") or {}).get("casos") or []
            predeterminados = list(dict.fromkeys(c["escenario"] for c in guardados)) if guardados else ["SIM-01", "SIM-02"]
            seleccion = st.multiselect("Escenarios del catálogo", list(ESCENARIOS), default=predeterminados,
                                       format_func=lambda v: f"{v} · {ESCENARIOS[v]['nombre']}")
            if st.button("Guardar plan sintético", disabled=not seleccion):
                accion(service.guardar_plan, store, sid, {"casos": [{"escenario": c} for c in seleccion]})
        with gemini:
            st.caption("Envía el catálogo ficticio, la cantidad y la complejidad. Revisa el plan validado antes de ejecutarlo.")
            cantidad_col, complejidad_col = st.columns(2)
            cantidad = cantidad_col.slider("Cantidad de casos", 2, 20, 5)
            complejidad = complejidad_col.selectbox("Complejidad", ["basica", "intermedia", "avanzada"],
                                                   format_func=lambda v: {"basica": "Básica", "intermedia": "Intermedia", "avanzada": "Avanzada"}[v])
            if st.button("Generar plan sintético con Gemini", type="primary"):
                from simulator.generador_ia import generar_plan
                plan = consultar(generar_plan, cantidad, complejidad)
                if plan:
                    plan["origen"] = "gemini"
                    if accion(service.guardar_plan, store, sid, plan):
                        st.caption("Plan guardado. Abre Revisar plan para consultar los casos.")
    else:
        aviso("Alcance de campo", "Seleccionar direcciones prepara el plan. Autoriza explícitamente los destinos y confirma su ejecución en el paso siguiente.")
        observados = [x["ip"] for x in s["inventario"]]
        origen = st.radio("Selección de destinos", ["Inventario de sesión", "Entrada manual"])
        if origen == "Inventario de sesión":
            if not observados:
                st.caption("Vincula logs en Inventario IoT o utiliza entrada manual autorizada.")
                destinos = []
            else:
                modo = st.radio("Modalidad de selección", ["Individual", "Múltiple", "Todos los autorizados del inventario"])
                if modo == "Individual":
                    previos = [ip for ip in s["alcance"]["destinos"] if ip in observados]
                    destinos = [st.selectbox("Dispositivo", observados, index=observados.index(previos[0]) if previos else 0)]
                elif modo == "Múltiple":
                    destinos = st.multiselect("Dispositivos", observados, default=[ip for ip in s["alcance"]["destinos"] if ip in observados])
                else:
                    destinos = [ip for ip in observados if ip in s["alcance"]["destinos"]]
                    st.caption("Solo incluye los activos del inventario que ya autorizaste. Para autorizar varios por primera vez, usa selección múltiple.")
                    st.write(destinos)
        else:
            entrada = st.text_area("IPv4 autorizadas (una por línea)", value="\n".join(s["alcance"]["destinos"]))
            destinos = entrada.split()
        casos = st.multiselect("Verificaciones permitidas", list(CATALOGO), default=s["alcance"]["casos"],
                               format_func=lambda v: f"{v} · {CATALOGO[v]['nombre']}")
        with st.expander("Puertos de las verificaciones · opciones avanzadas"):
            http = st.selectbox("Puerto HTTP", [80, 8080], index=[80, 8080].index(s["alcance"]["puerto_http"]))
            tls = st.selectbox("Puerto TLS", [443, 8443], index=[443, 8443].index(s["alcance"]["puerto_tls"]))
        alcance_confirmado = st.checkbox("Autorizo expresamente estos dispositivos, verificaciones y puertos dentro de la subred de la sesión")
        if st.button("Guardar alcance autorizado y plan manual", type="primary", disabled=not alcance_confirmado or not destinos or not casos):
            changed = accion(service.configurar_alcance, store, sid, destinos, casos, http, tls)
            if changed:
                accion(service.guardar_plan, store, sid, {"casos": [{"id": c} for c in casos]})
        s = store.get(sid)
        with st.expander("Planificar con Gemini (opcional)"):
            if st.button("Planificar verificaciones permitidas con Gemini", disabled=not s["alcance"]["casos"]):
                from simulator.planificador_campo import generar_plan_campo
                plan = accion(generar_plan_campo, s["alcance"]["casos"])
                if plan:
                    plan["origen"] = "gemini"
                    accion(service.guardar_plan, store, sid, plan)


def revisar_plan(s):
    if not s["plan"]:
        vacio("Aún no hay un plan validado", "Guarda los casos en el primer paso para revisar el plan.")
        return
    with superficie("plan_validado"):
        seccion("Plan guardado y validado", "Comprueba los casos antes de pasar a Ejecutar.", icon="escudo")
        origen = s["plan"].get("origen", "manual")
        chips([("Plan generado por Gemini" if origen == "gemini" else "Plan manual", "info" if origen == "gemini" else "neutral")])
        if origen == "gemini" and s["plan"].get("modelo"):
            st.caption("Modelo · " + s["plan"]["modelo"])
        tabla_datos(s["plan"]["casos"])
        if s["modalidad"] == "campo":
            mostrar_alcance_plan(s)


def mostrar_alcance_plan(s):
    alcance = s["alcance"]
    st.write("Destinos autorizados: " + ", ".join(alcance["destinos"]))
    st.caption(f"HTTP: {alcance['puerto_http']} · TLS: {alcance['puerto_tls']} · Subred: {alcance['subred']}")


def ejecutar_plan(store, s):
    if s["plan"]:
        seccion("Ejecutar el plan", "Usa el plan guardado en esta sesión.", icon="escudo")
        chips([(f"{len(s['plan']['casos'])} casos validados", "neutral")])
        if s["modalidad"] == "campo":
            tabla_datos(s["plan"]["casos"])
            mostrar_alcance_plan(s)
        with st.expander("Detalle del alcance guardado"):
            st.json(s["alcance"])
        if s["modalidad"] == "campo" and not s["ids"] and not s["live"]:
            st.warning("Sin fuente IDS asociada: se guardará disponibilidad, pero la detección IDS quedará como no evaluada.")
        autorizado = s["modalidad"] == "sintetica" or st.checkbox(
            "Confirmo la ejecución real del alcance y plan guardados que se muestran arriba",
            key="autorizar_sesion_" + service.huella(s))
        if st.button("Ejecutar plan de la sesión", type="primary", disabled=not autorizado):
            accion(service.ejecutar, store, s["id"], confirmado=autorizado, autorizacion=service.huella(s))
    else:
        vacio("Aún no hay un plan validado", "En Preparar alcance y plan, guarda los casos que quieres ejecutar.")


def resultados(store, s):
    if not s["runs"]:
        vacio("Aún no hay resultados", "Cuando termine una ejecución, aquí verás los resultados y su correlación IDS, si existe.")
        return
    seccion("Resultados de la sesión", "Consulta resultados, correlación y métricas calculadas.", icon="actividad")
    r = s["runs"][-1]
    contexto("Última ejecución", f"{r['id']} · {r['estado']}")
    tabla_datos(r["resultados"])
    matriz_y_metricas(s)
    with st.expander("Métricas completas y trazabilidad"):
        st.json(service.metricas(s))
    if r.get("correlacion_sintetica"):
        st.subheader("Correlación sintética · registros de la simulación")
        tabla_datos(r["correlacion_sintetica"]["resultados"])
        st.caption("Asociaciones entre casos y registros fabricados. No son detecciones de un sensor real.")
    corr = r.get("correlacion")
    if corr:
        contexto("Correlación IDS", corr["estado"])
        if corr.get("motivo"):
            st.info(corr["motivo"])
        if corr.get("resultados"):
            tabla_datos(corr["resultados"])
        if corr.get("avisos"):
            with st.expander("Avisos de lectura IDS"):
                for aviso in corr["avisos"][:50]:
                    st.text(aviso)
    if s["modalidad"] == "campo" and s["estado"] != "ejecutando":
        if st.button("Actualizar correlación con los IDS de esta sesión"):
            actualizado = accion(service.actualizar_correlacion, store, s["id"])
            if actualizado is not None:
                st.rerun()
    st.download_button("Resultados JSON de la sesión", json_bytes(r), file_name=f"{s['id']}-resultados.json", mime="application/json")
    st.download_button("Resultados CSV de la sesión", service.csv_resultados(r["resultados"]), file_name=f"{s['id']}-resultados.csv", mime="text/csv")


def evidencias():
    store = abrir_almacen()
    if store is None:
        return
    demo = sesion_demo()
    todas = [s for s in store.list() if not demo or s["id"] == demo]
    entornos = sorted({s["entorno"] for s in todas})
    contexto_demo = None
    if demo:
        with st.container(key="evidencias_contexto_demo", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            contexto_demo = st.empty()
            with st.popover("Sesión y filtros", icon=":material/tune:"):
                filtro_sesion, filtro_entorno, filtro_modalidad = st.container(), st.container(), st.container()
    else:
        filtro_sesion, filtro_entorno, filtro_modalidad = st.columns([2, 1, 1])
    filtros = Filtros(f"evidencias_demo_{demo}" if demo else "evidencias")
    entornos_opciones = [None, *entornos]
    modos = [None, "sintetica"] if demo else [None, "sintetica", "campo"]
    filtro = filtro_entorno.selectbox("Filtrar entorno", entornos_opciones, format_func=lambda v: "Todos" if v is None else v,
        index=filtros.indice("entorno", entornos_opciones), **filtros.widget("entorno"))
    modo = filtro_modalidad.selectbox("Filtrar modalidad", modos,
        format_func=lambda v: {None: "Todas", "sintetica": "Sintética", "campo": "Campo real"}[v],
        index=filtros.indice("modalidad", modos), **filtros.widget("modalidad"))
    sesiones_entorno = [s for s in todas if filtro is None or s["entorno"] == filtro]
    sesiones = [s for s in sesiones_entorno if modo is None or s["modalidad"] == modo]
    if not sesiones:
        filtro_sesion.selectbox("Sesión de evidencias", [], disabled=True, placeholder="Sin sesiones en esta selección")
        vacio("No hay evidencias", "Las sesiones guardarán automáticamente inventario, resultados, instantáneas IDS y análisis.")
        opciones_sesion("evidencias_vacias")
        return
    ids = [s["id"] for s in sesiones]
    activa = st.session_state.get("sesion_activa")
    st.session_state["selector_evidencias"] = activa if activa in ids else ids[0]
    def conservar_evidencia():
        st.session_state["sesion_activa"] = st.session_state["selector_evidencias"]
    sid = filtro_sesion.selectbox("Sesión de evidencias", ids, key="selector_evidencias", on_change=conservar_evidencia,
                       format_func=lambda v: next(f"{s['entorno']} · {MODALIDADES[s['modalidad']]} · {v[:8]}" for s in sesiones if s["id"] == v))
    s = store.get(sid)
    st.session_state["sesion_activa"] = sid
    if contexto_demo is not None:
        with contexto_demo.container():
            contexto_sesion(s, pagina_actual="evidence.py")
    else:
        contexto_sesion(s, pagina_actual="evidence.py")
    indicadores([("Evidencias", len(s["artifacts"]), "Archivos guardados con SHA-256", AZUL),
                 ("Ejecuciones", len(s["runs"]), "Historial de la sesión", AZUL),
                 ("Direcciones observadas", len(s["inventario"]), "Inventario asociado a esta sesión", AZUL)])
    enfocar_pestana("evidencias_vista")
    metricas_tab, artefactos_tab, export_tab, analisis_tab = st.tabs(
        PESTANAS_EVIDENCIAS, key="evidencias_vista", on_change="rerun")
    with metricas_tab:
        metricas_evidencias(s)
    with artefactos_tab:
        artefactos_evidencias(store, s)
    with export_tab:
        exportar_evidencias(store, s, filtro, sesiones_entorno)
    with analisis_tab:
        analisis_de_sesion(store, s, historial=True, abrir_local=etapa_demo() == 7)


def artefactos_evidencias(store, s):
    seccion("Biblioteca de evidencias", "Comprueba la huella SHA-256 al abrir una vista previa.", icon="archivo")
    if not s["artifacts"]:
        vacio("Sin artefactos guardados", "Vincula registros o ejecuta un plan para que aparezcan las evidencias de la sesión.")
    else:
        biblioteca, verificacion = st.columns([1.8, 1], gap="medium")
        with biblioteca:
            tabla_datos(s["artifacts"], height=320, column_order=["Tipo", "Nombre", "Creación (UTC)",
                        "Tamaño (bytes)", "SHA-256", "Identificador"])
        with verificacion, superficie("evidencias_integridad"):
            seccion("Verificar integridad", icon="escudo")
            aid = st.selectbox("Consultar artefacto", [a["id"] for a in s["artifacts"]],
                               format_func=lambda v: next(f"{a['tipo']} · {a['nombre']} · {a['creado_utc']}" for a in s["artifacts"] if a["id"] == v))
            comprobar = st.button("Comprobar y consultar evidencia", type="primary", width="stretch")
        if comprobar:
            data = accion(store.read, s["id"], aid)
            if data is not None:
                chips([("Integridad verificada · SHA-256", "success")])
                st.code(data[:50000].decode("utf-8", errors="replace"), language="text")
                st.caption("Vista previa limitada a 50 000 bytes; la exportación conserva el artefacto completo.")


def exportar_evidencias(store, s, filtro, sesiones_entorno):
    sid = s["id"]
    seccion("Preparar la entrega", "Exporta una copia verificable sin modificar las evidencias originales.", icon="archivo")
    if st.button("Preparar paquete ZIP con SHA-256", type="primary", icon=":material/folder_zip:"):
        data = accion(store.bundle, sid)
        if data:
            st.session_state["paquete_evidencia"] = (sid, s["revision"], data)
    paquete = st.session_state.get("paquete_evidencia")
    if paquete and paquete[:2] == (sid, s["revision"]):
        st.download_button("Descargar paquete de la sesión", paquete[2], file_name=f"{sid}.zip", mime="application/zip")
        import io, zipfile
        with zipfile.ZipFile(io.BytesIO(paquete[2])) as archive:
            manifest = archive.read("SHA256SUMS.txt")
        st.download_button("Descargar manifiesto de integridad", manifest, file_name=f"{sid}-SHA256SUMS.txt", mime="text/plain")
    with panel("Archivos individuales", icon="archivo"):
        columnas = st.columns(3 if s["runs"] else 2)
        columnas[0].download_button("Descargar evidencia JSON de la sesión", json_bytes(s), file_name=f"{sid}-sesion.json", mime="application/json", width="stretch")
        columnas[1].download_button("Descargar métricas CSV", service.csv_metricas(s), file_name=f"{sid}-metricas.csv", mime="text/csv", width="stretch")
        if s["runs"]:
            columnas[2].download_button("Descargar resultados experimentales CSV", service.csv_resultados(s["runs"][-1]["resultados"]), file_name=f"{sid}-experimento.csv", mime="text/csv", width="stretch")
    if filtro is not None:
        with st.expander("Exportar todas las sesiones del entorno"):
            st.caption("Incluye todas las modalidades del entorno, separadas por sesión.")
            revisiones = [(s["id"], s["revision"]) for s in sesiones_entorno]
            if st.button("Preparar paquete de todo el entorno"):
                data = accion(store.bundle_environment, filtro)
                if data:
                    st.session_state["paquete_entorno"] = (filtro, revisiones, data)
            paquete = st.session_state.get("paquete_entorno")
            if paquete and paquete[:2] == (filtro, revisiones):
                st.download_button("Descargar evidencias del entorno", paquete[2], file_name="evidencias_entorno.zip", mime="application/zip")


def metricas_evidencias(s):
    seccion("Métricas experimentales · capítulo IV", "Cada medida conserva su origen y denominador.", icon="actividad")
    if s["runs"]:
        with superficie("metricas"):
            matriz_y_metricas(s, en_paralelo=True)
            st.caption("N/D indica que falta una medida. Una alerta no confirma una vulnerabilidad.")
    else:
        vacio("Sin ejecuciones registradas", "Ejecuta un plan para consultar sus métricas y resultados experimentales.")
    with st.expander("Metodología y métricas JSON completas"):
        aviso("Cómo interpretar las métricas", "La disponibilidad cuenta comprobaciones con respuesta entre resultados válidos. Excluye errores de ejecución y no implica seguridad. Alertas observadas y clasificación sintética son medidas distintas. N/D significa que falta una medida. La detección general requiere verdad de referencia.")
        st.json(service.metricas(s))
    with st.expander("Referencia para el capítulo IV"):
        st.caption("4.1 Entorno y preparación · 4.2.4 Resultados de evaluación · 4.2.5 Análisis y mitigaciones. Ajusta la referencia a los títulos finales del documento.")


def configuracion():
    from evaluation.runtime import diagnostico
    d = diagnostico()
    chips([(d["plataforma"], "info"), (f"Python {d['python']}", "neutral"), ("Diagnóstico local", "neutral")])
    indicadores([("Dependencias disponibles", sum(bool(v) for v in d["paquetes"].values()), f"De {len(d['paquetes'])} paquetes consultados", AZUL),
                 ("Herramientas encontradas", sum(bool(v) for v in d["herramientas"].values()), "No acredita procesos activos", AZUL)])
    capacidades, dependencias, rutas = st.tabs(["Capacidades", "Dependencias", "Rutas y almacenamiento"])
    with capacidades:
        local, gemini = st.columns([1.45, 1], gap="medium")
        with local:
            seccion("Capacidades del entorno", "Revisión de plataforma, instalación y configuración local.", icon="escudo")
            capacidades_locales = [
                ("Herramientas para captura Linux",
                 "Detectadas" if d["captura_disponible"] else "Plataforma o herramientas no compatibles", d["permisos_captura"]),
                ("Gemini", d["ia"], "SDK y configuración del proceso"),
            ]
            filas = "".join(f"<div><dt>{escape(nombre)}</dt><dd>{escape(estado)}<small>{escape(detalle)}</small></dd></div>"
                            for nombre, estado, detalle in capacidades_locales)
            st.html(f'<dl class="soc-diagnostico">{filas}</dl>')
            aviso("Control del sensor", "Monitor en vivo consulta el servicio local de Kali y muestra el estado de los procesos. Windows permite analizar archivos y ejecutar simulaciones.")
        with gemini, superficie("config_gemini"):
            diagnostico_gemini()
            st.caption("El diagnóstico inicial mantiene las claves ocultas y se ejecuta localmente.")
    with dependencias:
        seccion("Dependencias instaladas", "Versiones detectadas en este intérprete Python.", icon="archivo")
        tabla_datos([{"Dependencia": n, "Estado": "Instalada" if v else "No encontrada", "Versión": v or "—"}
                     for n, v in d["paquetes"].items()])
        with st.expander("Herramientas del sensor y rutas de ejecución"):
            tabla_datos([{"Herramienta": n, "Estado": "Detectada" if p else "No encontrada", "Ruta local": p or "—"}
                         for n, p in d["herramientas"].items()])
    with rutas:
        seccion("Almacenamiento local", "Conserva estas rutas para volver a tus sesiones y evidencias.", icon="archivo")
        st.code(d["lab_dir"], language="text")
        tabla_datos(d["rutas"])
        st.caption("Configura LAB_DIR antes de iniciar. Es la base compartida por exportaciones, monitor y sesiones.")
