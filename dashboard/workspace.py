"""Flujos integrados sobre sesiones persistentes, sin ejecución implícita de red."""
from pathlib import Path
import json
import sqlite3

import streamlit as st

from dashboard.ui import contexto, indicadores, tabla_datos, vacio, AZUL, mostrar_recomendaciones, matriz_y_metricas
from dashboard.navigation import contexto_sesion, opciones_sesion
from evaluation.store import Store, json_bytes
from evaluation import service
from evaluation.privacy import resumen_sesion, analizar_sesion
from simulator.escenarios import ESCENARIOS, catalogo_visual
from simulator.planificador_campo import CATALOGO

ROOT = Path(__file__).resolve().parents[1]


def abrir_almacen():
    try:
        store = Store()
        store.list()
        return store
    except (sqlite3.Error, OSError, ValueError):
        st.error("No se pudo abrir el almacén de sesiones. Revisa LAB_DIR y sus permisos en Configuración. "
                 "Si la base está dañada, conserva una copia y restaura un respaldo; no se reinicia ni se borra automáticamente.")
        return None


def selector(store, *, modalidad=None):
    sesiones = [s for s in store.list() if modalidad is None or s["modalidad"] == modalidad]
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
                       format_func=lambda v: next(f"{s['entorno']} · {s['modalidad']} · {s['creada_utc'][:16]} · {v[:8]}" for s in sesiones if s["id"] == v))
    st.session_state["sesion_activa"] = sid
    s = store.get(sid)
    contexto_sesion(s)
    return s


def accion(func, *args, **kwargs):
    try:
        with st.spinner("Procesando y guardando evidencias de la sesión..."):
            result = func(*args, **kwargs)
        st.success("Operación guardada en la sesión.")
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
    with st.expander("Crear sesión de evaluación", expanded=not store.list()):
        modalidad = st.selectbox("Modalidad de la sesión", ["sintetica", "campo"],
                                format_func=lambda v: {"sintetica": "Simulación sintética", "campo": "Verificaciones de campo"}[v])
        with st.form("crear_sesion"):
            entorno = st.text_input("Entorno", value="Laboratorio")
            direccion = st.text_input("IP del evaluador / prefijo", placeholder="IP asignada y prefijo de red") if modalidad == "campo" else ""
            if modalidad == "campo":
                st.caption("Se calcula el límite de red y se guarda el origen de las verificaciones. Ningún destino queda autorizado automáticamente.")
            if st.form_submit_button("Crear sesión", type="primary"):
                def crear():
                    subred, sensor = service.red_desde_evaluador(direccion) if modalidad == "campo" else ("", "")
                    return store.create(entorno, modalidad, subred, sensor)
                s = accion(crear)
                if s:
                    st.session_state["sesion_activa"] = s["id"]
    s = selector(store)
    if not s:
        return
    indicadores([("Ejecuciones", len(s["runs"]), "Historial persistente", AZUL),
                 ("Dispositivos autorizados", len(s["alcance"]["destinos"]), "Solo alcance explícito", AZUL),
                 ("Evidencias", len(s["artifacts"]), "Con hash SHA-256", AZUL)])
    with st.expander("Alcance y configuración avanzada"):
        st.json(s["alcance"])
        if s["modalidad"] == "campo" and s["estado"] != "ejecutando":
            sensor = st.text_input("IP del sensor de esta sesión", value=s["alcance"]["sensor"])
            if st.button("Guardar IP del sensor", disabled=sensor == s["alcance"]["sensor"]):
                accion(service.configurar_sensor, store, s["id"], sensor)
                st.caption("Si cambió el sensor, revisa y autoriza un nuevo plan antes de ejecutar.")
    from dashboard.navigation import PASOS, siguiente_paso
    paso = PASOS[siguiente_paso(s)]
    if st.button("Siguiente paso: " + paso[0], width="stretch"):
        from dashboard.navigation import navegar
        navegar(paso[1])
    if s["estado"] == "ejecutando":
        st.info("La sesión está en ejecución en otra vista, o fue interrumpida. Puedes seguir consultando el monitor en otra pestaña.")
        recuperar = st.checkbox("He comprobado que ninguna pestaña ni proceso continúa esta ejecución")
        if st.button("Marcar ejecución como interrumpida", disabled=not recuperar):
            accion(service.recuperar_interrumpida, store, s["id"])


def fuentes(store, s):
    if s["estado"] == "ejecutando":
        st.info("Las fuentes se mantienen fijas durante la ejecución.")
        return
    st.subheader("Vincular evidencia local e inventario")
    if st.button("Cargar muestras sintéticas en esta sesión"):
        archivos = {n: (ROOT / "data/sample" / n).read_bytes() for n in ("eve.json", "zeek_conn.json")}
        accion(service.vincular_logs, store, s["id"], archivos, "sintetica")
    from dashboard.pruebas_locales import listar_pruebas
    exports = listar_pruebas()
    procedencia = st.selectbox("Procedencia de la captura", ["sin_verificar", "real", "sintetica"],
                               index=["sin_verificar", "real", "sintetica"].index(s["procedencia"]),
                               format_func=lambda v: {"sin_verificar": "Sin verificar", "real": "Captura real autorizada", "sintetica": "Sintética"}[v])
    if exports:
        export = st.selectbox("Exportación local con manifiesto SHA-256", exports)
        if st.button("Vincular exportación y generar inventario"):
            accion(service.importar_exportacion, store, s["id"], export, procedencia)
    else:
        st.caption("Sin exportaciones en LAB_DIR/export. Puedes cargar muestras o importar logs originales.")
    with st.expander("Importar logs originales a la sesión"):
        archivos = st.file_uploader("EVE y Zeek JSON (nombres originales permitidos)", type=["json"], accept_multiple_files=True)
        if st.button("Guardar logs e inventario", disabled=not archivos):
            if len({f.name for f in archivos}) != len(archivos):
                st.error("No se admiten nombres duplicados.")
            else:
                accion(service.vincular_logs, store, s["id"], {f.name: f.getvalue() for f in archivos}, procedencia)
    if s["modalidad"] == "campo":
        confirmar = st.checkbox("Confirmo que el EVE local en vivo corresponde a esta sesión y a su alcance autorizado")
        if st.button("Asociar fuente IDS en vivo", disabled=not confirmar):
            accion(service.vincular_live, store, s["id"])
        st.caption("La asociación es explícita. Al finalizar cada lote se conserva una instantánea y se correlaciona por IP, puerto e intervalo. No inicia ni detiene sensores.")


def inventario():
    store = abrir_almacen()
    if store is None:
        return
    s = selector(store)
    if not s:
        return
    if not s.get("demostracion"):
        with st.expander("Vincular registros e inventario", expanded=not s["inventario"]):
            fuentes(store, s)
    else:
        st.info("Inventario sintético de la demostración. IP de documentación; no se descubrieron ni consultaron dispositivos.")
    s = store.get(s["id"])
    if s["live"]:
        st.info("Fuente en vivo asociada. El inventario puede proceder de una captura histórica; no demuestra disponibilidad actual.")
    contexto("Procedencia del inventario", s.get("inventario_procedencia", "sin_verificar"))
    contexto("Procedencia de la fuente IDS actual", s["procedencia"])
    if s["inventario"]:
        equipos = s["inventario"]
        protocolos = sorted({p for d in equipos for p in d["protocolos"]})
        servicios = sorted({p for d in equipos for p in d["servicios_posibles"]})
        indicadores([("Direcciones observadas", len(equipos), "Inventario completo de sesión", AZUL),
                     ("Asociadas a alertas", sum(d["alertas_ids"] > 0 for d in equipos), "Una alerta no confirma vulnerabilidad", AZUL)])
        st.write("Protocolos observados: " + (", ".join(protocolos) or "Sin datos"))
        st.write("Servicios posibles: " + (", ".join(servicios) or "Sin datos"))
        cols = st.columns(2)
        buscar = cols[0].text_input("Buscar IP en inventario")
        protocolo = cols[1].selectbox("Protocolo del inventario", ["Todos", *protocolos])
        filtrados = [d for d in equipos if buscar.strip() in d["ip"] and (protocolo == "Todos" or protocolo in d["protocolos"])]
        tabla_datos(filtrados)
        datos, manifiesto = service.exportar_inventario(s, filtrados)
        st.caption(f"Exportación de {len(filtrados)} de {len(equipos)} direcciones. Fecha del inventario: " + json.loads(datos["inventario.json"])["fecha_utc"])
        cols = st.columns(2)
        for col, (nombre, contenido) in zip(cols, datos.items()):
            col.download_button("Descargar inventario " + nombre.rsplit(".", 1)[1].upper(), contenido,
                                file_name=nombre, mime="application/json" if nombre.endswith("json") else "text/csv")
        st.download_button("Descargar manifiesto SHA-256 del inventario", manifiesto, file_name="SHA256SUMS.txt", mime="text/plain")
        st.caption("Observar un activo o servicio no acredita autorización ni vulnerabilidad. La selección autorizada se realiza en Pruebas de seguridad.")
    else:
        vacio("Sin inventario de sesión", "Vincula una exportación o logs originales para generarlo automáticamente.")


def pruebas():
    store = abrir_almacen()
    if store is None:
        return
    s = selector(store)
    if not s:
        return
    sid = s["id"]
    with st.expander("Catálogo defensivo · objetivo, expectativa y limitaciones", expanded=False):
        tabla_datos(catalogo_visual(s["modalidad"]))
    monitor_url = "/" + st.get_option("server.baseUrlPath").strip("/")
    st.link_button("Abrir monitor en otra pestaña", monitor_url.rstrip("/") + "/monitor")
    if s["estado"] == "ejecutando":
        st.info("Esta sesión ya tiene una ejecución. El monitor y la consulta de evidencias siguen disponibles en otras pestañas.")
        st.button("Actualizar estado")
        resultados(store, s)
        return
    if s["modalidad"] == "sintetica":
        st.info("Modalidad sintética: solo registros fabricados y clasificación local. No se contactan dispositivos.")
        seleccion = st.multiselect("Escenarios del catálogo", list(ESCENARIOS), default=["SIM-01", "SIM-02"],
                                   format_func=lambda v: f"{v} · {ESCENARIOS[v]['nombre']}")
        if st.button("Guardar plan sintético", disabled=not seleccion):
            accion(service.guardar_plan, store, sid, {"casos": [{"escenario": c} for c in seleccion]})
        with st.expander("Planificar con Gemini (opcional)"):
            cantidad = st.slider("Cantidad de casos", 2, 20, 5)
            complejidad = st.selectbox("Complejidad", ["basica", "intermedia", "avanzada"],
                                      format_func=lambda v: {"basica": "Básica", "intermedia": "Intermedia", "avanzada": "Avanzada"}[v])
            if st.button("Generar plan sintético con Gemini"):
                from simulator.generador_ia import generar_plan
                plan = accion(generar_plan, cantidad, complejidad)
                if plan:
                    plan["origen"] = "gemini"
                    accion(service.guardar_plan, store, sid, plan)
    else:
        st.info("Modalidad de campo: únicamente verificaciones no destructivas. No se ejecutan al cambiar de página o seleccionar un plan.")
        st.subheader("Dispositivos y verificaciones autorizados")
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
        if st.button("Guardar alcance autorizado y plan manual", disabled=not alcance_confirmado or not destinos or not casos):
            changed = accion(service.configurar_alcance, store, sid, destinos, casos, http, tls)
            if changed:
                accion(service.guardar_plan, store, sid, {"casos": [{"id": c} for c in casos]})
        s = store.get(sid)
        if st.button("Planificar verificaciones permitidas con Gemini", disabled=not s["alcance"]["casos"]):
            from simulator.planificador_campo import generar_plan_campo
            plan = accion(generar_plan_campo, s["alcance"]["casos"])
            if plan:
                plan["origen"] = "gemini"
                accion(service.guardar_plan, store, sid, plan)
    s = store.get(sid)
    if s["plan"]:
        st.subheader("Plan guardado y validado")
        tabla_datos(s["plan"]["casos"])
        st.json(s["alcance"])
        if s["modalidad"] == "campo" and not s["ids"] and not s["live"]:
            st.warning("Sin fuente IDS asociada: se guardará disponibilidad, pero la detección IDS quedará como no evaluada.")
        autorizado = s["modalidad"] == "sintetica" or st.checkbox(
            "Confirmo la ejecución real del alcance y plan guardados que se muestran arriba",
            key="autorizar_sesion_" + service.huella(s))
        if st.button("Ejecutar plan de la sesión", type="primary", disabled=not autorizado):
            accion(service.ejecutar, store, sid, confirmado=autorizado, autorizacion=service.huella(s))
    resultados(store, store.get(sid))


def resultados(store, s):
    if not s["runs"]:
        return
    st.subheader("Resultados de la sesión")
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
    entornos = sorted({s["entorno"] for s in store.list()})
    filtro = st.selectbox("Filtrar entorno", [None, *entornos], format_func=lambda v: "Todos" if v is None else v)
    modo = st.selectbox("Filtrar modalidad", [None, "sintetica", "campo"],
                        format_func=lambda v: {None: "Todas", "sintetica": "Sintética", "campo": "Campo real"}[v])
    sesiones = [s for s in store.list(filtro) if modo is None or s["modalidad"] == modo]
    if not sesiones:
        vacio("No hay evidencias", "Las sesiones guardarán automáticamente inventario, resultados, instantáneas IDS y análisis.")
        opciones_sesion("evidencias_vacias")
        return
    if filtro is not None:
        st.caption("El paquete del entorno incluye todas sus modalidades, separadas en sesiones; el filtro de modalidad se aplica a la consulta.")
        if st.button("Preparar paquete de todo el entorno"):
            data = accion(store.bundle_environment, filtro)
            if data:
                st.session_state["paquete_entorno"] = (filtro, [(s["id"], s["revision"]) for s in sesiones], data)
        paquete = st.session_state.get("paquete_entorno")
        if paquete and paquete[:2] == (filtro, [(s["id"], s["revision"]) for s in sesiones]):
            st.download_button("Descargar evidencias del entorno", paquete[2], file_name="evidencias_entorno.zip", mime="application/zip")
    ids = [s["id"] for s in sesiones]
    activa = st.session_state.get("sesion_activa")
    st.session_state["selector_evidencias"] = activa if activa in ids else ids[0]
    def conservar_evidencia():
        st.session_state["sesion_activa"] = st.session_state["selector_evidencias"]
    sid = st.selectbox("Sesión de evidencias", ids, key="selector_evidencias", on_change=conservar_evidencia,
                       format_func=lambda v: next(f"{s['entorno']} · {s['modalidad']} · {v[:8]}" for s in sesiones if s["id"] == v))
    s = store.get(sid)
    st.session_state["sesion_activa"] = sid
    contexto_sesion(s)
    tabla_datos(s["artifacts"])
    if s["artifacts"]:
        aid = st.selectbox("Consultar artefacto", [a["id"] for a in s["artifacts"]],
                           format_func=lambda v: next(f"{a['tipo']} · {a['nombre']} · {a['creado_utc']}" for a in s["artifacts"] if a["id"] == v))
        if st.button("Comprobar y consultar evidencia"):
            data = accion(store.read, sid, aid)
            if data is not None:
                st.code(data[:50000].decode("utf-8", errors="replace"), language="text")
                st.caption("Vista previa limitada a 50 000 bytes; la exportación conserva el artefacto completo.")
    if st.button("Preparar paquete ZIP con SHA-256"):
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
    st.subheader("Métricas experimentales · capítulo IV")
    matriz_y_metricas(s)
    with st.expander("Métricas JSON completas"):
        st.json(service.metricas(s))
    st.caption("Referencia orientativa: 4.1, entorno y preparación; 4.2.4, resultados de evaluación; 4.2.5, análisis y mitigaciones. Ajustar a los títulos finales del documento académico.")
    st.download_button("Descargar evidencia JSON de la sesión", json_bytes(s), file_name=f"{sid}-sesion.json", mime="application/json")
    if s["runs"]:
        st.download_button("Descargar resultados experimentales CSV", service.csv_resultados(s["runs"][-1]["resultados"]), file_name=f"{sid}-experimento.csv", mime="text/csv")
    st.download_button("Descargar métricas CSV", service.csv_metricas(s), file_name=f"{sid}-metricas.csv", mime="text/csv")
    st.caption("La disponibilidad es el porcentaje de comprobaciones con respuesta entre resultados válidos; excluye errores de ejecución. No equivale a seguridad del dispositivo. Alertas observadas y clasificación sintética son medidas distintas. N/D no significa cero. No se calcula detección general sin verdad de referencia.")
    if s["runs"] and s["estado"] != "ejecutando":
        st.subheader("Análisis y mitigaciones con IA")
        if s.get("recomendaciones_offline"):
            mostrar_recomendaciones(s["recomendaciones_offline"], offline=True)
        st.caption("Solo se envía el objeto agregado de abajo: sin IP, entorno, firmas, logs ni texto libre del operador.")
        st.json(resumen_sesion(s))
        if st.button("Analizar resumen sanitizado con Gemini"):
            response = accion(analizar_sesion, store, sid)
            if response:
                mostrar_recomendaciones(response)


def configuracion():
    from evaluation.runtime import diagnostico
    d = diagnostico()
    contexto(d["plataforma"], f"Python {d['python']} · La consulta es local y no prueba conexiones.")
    st.subheader("Directorios")
    st.code(d["lab_dir"], language="text")
    tabla_datos(d["rutas"])
    st.caption("Configura LAB_DIR antes de iniciar. Se utiliza la misma base para exportaciones, monitor y sesiones; no hay rutas de usuario fijadas en el código.")
    tabla_datos([{"Dependencia": n, "Versión instalada": v or "No instalada"} for n, v in d["paquetes"].items()])
    tabla_datos([{"Herramienta": n, "Ruta local": p or "No encontrada"} for n, p in d["herramientas"].items()])
    contexto("Captura Linux", "Herramientas encontradas; permisos y ejecución no verificados" if d["captura_disponible"] else "No disponible en esta plataforma o faltan herramientas")
    st.caption(d["permisos_captura"])
    contexto("Disponibilidad de IA", d["ia"])
    st.caption("No se leen claves ni archivos .env en este diagnóstico. Una clave presente no demuestra acceso al proveedor.")
    st.info("Windows puede iniciar Dashboard y simulaciones sin Suricata ni Zeek. Las capturas se inician explícitamente mediante los scripts de Kali, nunca al abrir una página.")
