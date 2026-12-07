"""Orquestación de sesiones: catálogos cerrados, alcance y evidencias por ejecución."""
import csv
import hashlib
import io
import ipaddress
import json
from pathlib import Path
import tempfile
from time import perf_counter
import uuid
import subprocess
import re
from datetime import datetime

from .store import ahora, json_bytes, lab_dir, MAX_ARTIFACT
from simulator.campo import validar_destino
from simulator.escenarios import ESCENARIOS
from simulator.planificador_campo import CATALOGO

LOGS = {"eve.json", "zeek_conn.json", "zeek_http.json", "zeek_dns.json", "zeek_notice.json", "zeek_ssl.json"}


def red_desde_evaluador(direccion):
    """Deriva el límite pasivo y el origen; no autoriza destinos ni abre conexiones."""
    if "/" not in direccion:
        raise ValueError("Indica la IP del evaluador con su prefijo de red.")
    try:
        interfaz = ipaddress.IPv4Interface(direccion.strip())
    except ValueError as error:
        raise ValueError("Dirección del evaluador o prefijo IPv4 inválido.") from error
    validar_destino(str(interfaz.ip), str(interfaz.network))
    return str(interfaz.network), str(interfaz.ip)


def exportar_inventario(s, dispositivos=None):
    """Exporta un snapshot; no modifica la sesión al visualizar o descargar."""
    fuentes = set(s.get("inventario_fuentes", []))
    evidencias = [a for a in s["artifacts"] if a["id"] in fuentes]
    fecha = s.get("inventario_fecha_utc") or next(
        (a["creado_utc"] for a in reversed(s["artifacts"]) if a["tipo"] == "inventario"), s["creada_utc"])
    meta = {"sesion_id": s["id"], "entorno": s["entorno"], "modalidad": s["modalidad"],
            "fecha_utc": fecha, "procedencia": s.get("inventario_procedencia", "sin_verificar")}
    dispositivos = s["inventario"] if dispositivos is None else dispositivos
    documento = {**meta, "fuentes": evidencias, "dispositivos": dispositivos,
                 "total_exportado": len(dispositivos), "total_observado": len(s["inventario"])}
    filas = [{**meta, **d} for d in dispositivos]
    csv_data = csv_resultados(filas) if filas else (",".join([*meta, "ip"]) + "\n").encode("utf-8")
    datos = {"inventario.json": json_bytes(documento), "inventario.csv": csv_data}
    manifiesto = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in datos.items()).encode()
    return datos, manifiesto


def editable(s):
    if s["estado"] == "ejecutando":
        raise ValueError("La sesión está ejecutándose; no se puede cambiar su configuración.")
    if s.get("captura_inicio_pendiente"):
        raise ValueError("Resuelve la solicitud de captura pendiente desde Monitor en vivo antes de cambiar o ejecutar esta sesión.")


def configurar_alcance(store, sid, destinos, casos, puerto_http=80, puerto_tls=443):
    s = store.get(sid)
    if s["modalidad"] != "campo":
        raise ValueError("El alcance real solo corresponde a sesiones de campo.")
    if not isinstance(destinos, list) or not 1 <= len(destinos) <= 10:
        raise ValueError("Autoriza entre 1 y 10 dispositivos por sesión.")
    destinos = sorted({validar_destino(ip, s["alcance"]["subred"]) for ip in destinos})
    if not isinstance(casos, list) or not casos or any(type(c) is not str or c not in CATALOGO for c in casos):
        raise ValueError("Selecciona verificaciones del catálogo permitido.")
    if type(puerto_http) is not int or puerto_http not in (80, 8080) or type(puerto_tls) is not int or puerto_tls not in (443, 8443):
        raise ValueError("Puerto no permitido.")
    def update(doc):
        editable(doc)
        doc["alcance"].update(destinos=destinos, casos=list(dict.fromkeys(casos)),
                              puerto_http=puerto_http, puerto_tls=puerto_tls)
        doc["plan"] = None
        doc["estado"] = "borrador"
    return store.mutate(sid, update)


def guardar_plan(store, sid, plan):
    s = store.get(sid)
    if (not isinstance(plan, dict) or set(plan) - {"casos", "modelo", "complejidad", "cantidad", "segundos_generacion", "modo", "origen", "tiempo_generacion", "generacion_ms"}
            or not isinstance(plan.get("casos"), list) or not 1 <= len(plan["casos"]) <= 20):
        raise ValueError("Plan estructurado inválido: se admiten de 1 a 20 casos.")
    casos = []
    if s["modalidad"] == "sintetica":
        for i, c in enumerate(plan["casos"], 1):
            if (not isinstance(c, dict) or set(c) - {"case_id", "escenario", "nombre", "descripcion", "categoria", "esperado", "modo"}
                    or not isinstance(c.get("escenario"), str) or c["escenario"] not in ESCENARIOS):
                raise ValueError("El plan solo admite escenarios del catálogo, nunca comandos.")
            codigo = c["escenario"]
            casos.append({"case_id": f"CASO-{i:03d}", "escenario": codigo, **ESCENARIOS[codigo]})
    else:
        for c in plan["casos"]:
            if (not isinstance(c, dict) or set(c) - {"id", "nombre", "objetivo"}
                    or not isinstance(c.get("id"), str) or c["id"] not in s["alcance"]["casos"]):
                raise ValueError("Verificación fuera del alcance permitido.")
            if c["id"] in [x["id"] for x in casos]:
                raise ValueError("Verificación duplicada.")
            casos.append({"id": c["id"], **CATALOGO[c["id"]]})
    seguro = {"casos": casos, "origen": "gemini" if plan.get("origen") == "gemini" else "manual"}
    if seguro["origen"] == "gemini":
        modelo = plan.get("modelo")
        if isinstance(modelo, str) and re.fullmatch(r"[a-zA-Z0-9._/-]{1,120}", modelo):
            seguro["modelo"] = modelo
        segundos = plan.get("segundos_generacion", plan.get("tiempo_generacion"))
        if segundos is None and type(plan.get("generacion_ms")) in (int, float):
            segundos = plan["generacion_ms"] / 1000
        if type(segundos) in (int, float) and 0 <= segundos <= 300:
            seguro["generacion_ms"] = round(segundos * 1000, 3)
    def update(doc):
        editable(doc)
        # Validar nuevamente contra la versión actual dentro de la transacción.
        if doc["alcance"] != s["alcance"]:
            raise ValueError("El alcance cambió; vuelve a planificar.")
        doc["plan"] = seguro
        doc["estado"] = "lista"
    return store.mutate(sid, update)


def huella(s):
    return hashlib.sha256(json_bytes({"id": s["id"], "alcance": s["alcance"], "plan": s["plan"]})).hexdigest()


def configurar_sensor(store, sid, sensor):
    s = store.get(sid)
    sensor = validar_destino(sensor, s["alcance"]["subred"])
    def update(doc):
        editable(doc)
        doc["alcance"]["sensor"] = sensor
        doc["plan"] = None
        doc["estado"] = "borrador"
    return store.mutate(sid, update)


def eventos_sesion(store, s):
    from core import process
    with tempfile.TemporaryDirectory(prefix="iot-session-") as tmp:
        paths = []
        for aid in s["ids"]:
            p = Path(tmp) / f"{len(paths)}.json"
            p.write_bytes(store.read(s["id"], aid))
            paths.append(p)
        events, errors = process(*paths)
    return events, errors


def eventos_sesion_recientes(store, s, limite=1000):
    """Vista acotada JSON/JSONL; la exportación conserva la validación íntegra."""
    from core import normalize, classify
    eventos, avisos, vistos = [], [], set()
    for aid in s["ids"]:
        data, parcial = store.preview(s["id"], aid)
        if parcial:
            data = data.partition(b"\n")[2]
            avisos.append("Vista parcial: últimos 2 MiB por archivo; hash completo se verifica al exportar. Arreglos JSON grandes requieren JSONL.")
        texto = data.decode("utf-8-sig", errors="replace").strip()
        try:
            objeto = json.loads(texto)
            registros = objeto if isinstance(objeto, list) else [objeto]
        except json.JSONDecodeError:
            registros = []
            for linea in texto.splitlines():
                if not linea.strip() or linea.startswith("#"):
                    continue
                try:
                    registros.append(json.loads(linea))
                except json.JSONDecodeError:
                    avisos.append("Registro inválido omitido en la vista.")
        for registro in registros:
            evento = normalize(registro) if isinstance(registro, dict) else None
            if evento and evento["id"] not in vistos:
                vistos.add(evento["id"])
                eventos.append(evento)
    classify(eventos)
    eventos.sort(key=lambda e: e["timestamp"] or "")
    return eventos[-limite:], avisos


def vincular_logs(store, sid, archivos, procedencia, inventario=True):
    """Acepta bytes locales ya seleccionados, no rutas arbitrarias ni archivos .env."""
    if procedencia not in ("real", "sintetica", "sin_verificar"):
        raise ValueError("Procedencia desconocida.")
    s = store.get(sid)
    editable(s)
    if s.get("demostracion"):
        raise ValueError("La demostración solo utiliza sus registros generados; importa otras fuentes en una sesión diferente.")
    if s["modalidad"] == "sintetica" and procedencia != "sintetica":
        raise ValueError("Una sesión sintética no puede incorporar evidencia real.")
    if not isinstance(archivos, dict) or not archivos or len(archivos) > 6 or any(n not in LOGS for n in archivos):
        raise ValueError("Selecciona logs EVE/Zeek permitidos.")
    if any(not isinstance(d, bytes) or len(d) > MAX_ARTIFACT for d in archivos.values()):
        raise ValueError("Los logs deben ser bytes y no superar 32 MiB cada uno.")
    actuales = {a["nombre"]: a for a in s["artifacts"] if a["id"] in s["ids"]}
    mismos = set(actuales) == set(archivos) and all(
        actuales[n]["sha256"] == hashlib.sha256(d).hexdigest() for n, d in archivos.items())
    if mismos and s["procedencia"] == procedencia and not s["live"]:
        for a in actuales.values():
            store.read(sid, a["id"])  # Verificar integridad antes de reutilizar.
        if inventario and s["alcance"]["subred"] and s["inventario_fuentes"] != s["ids"]:
            return generar_inventario_sesion(store, sid)
        return s
    if sum(map(len, archivos.values())) + sum(a["bytes"] for a in s["artifacts"]) > 128 * 1024 * 1024:
        raise ValueError("La importación supera la capacidad de la sesión.")
    # Comprobar el lote antes de sustituir una asociación de evidencia válida.
    from core import process
    with tempfile.TemporaryDirectory(prefix="iot-validate-") as tmp:
        paths = []
        for name, data in archivos.items():
            p = Path(tmp) / name
            p.write_bytes(data); paths.append(p)
        events, warnings = process(*paths)
        if not events:
            raise ValueError("El lote no contiene registros de red reconocidos.")
    refs = [store.add(sid, n, "log_ids", d)["id"] for n, d in archivos.items()]
    def update(doc):
        editable(doc)
        doc["ids"] = refs
        doc["procedencia"] = procedencia
        doc["live"] = False
        doc["avisos_fuente"] = len(warnings)
    s = store.mutate(sid, update)
    if inventario and s["alcance"]["subred"]:
        generar_inventario_sesion(store, sid)
    return store.get(sid)


def importar_exportacion(store, sid, nombre, procedencia):
    from dashboard.pruebas_locales import verificar_prueba
    datos = verificar_prueba(nombre, con_datos=True)
    return vincular_logs(store, sid, datos, procedencia)


def generar_inventario_sesion(store, sid):
    from simulator.inventario import generar_inventario
    s = store.get(sid)
    editable(s)
    subred = "0.0.0.0/0" if s["modalidad"] == "sintetica" and s.get("demostracion") else s["alcance"]["subred"]
    if not s["ids"] or not subred:
        raise ValueError("Vincula logs e indica una subred de campo para crear el inventario.")
    with tempfile.TemporaryDirectory(prefix="iot-inventory-") as tmp:
        paths = []
        for i, aid in enumerate(s["ids"]):
            p = Path(tmp) / f"{i}.json"
            p.write_bytes(store.read(sid, aid)); paths.append(p)
        resultado = generar_inventario(paths, subred)
    resultado.update(modalidad=s["modalidad"], procedencia=s["procedencia"])
    if s.get("demostracion"):
        resultado["limite_inventario"] = "IPs sintéticas de documentación. El filtro 0.0.0.0/0 es pasivo y no autoriza captura ni verificaciones reales."
    store.add(sid, "inventario.json", "inventario", json_bytes(resultado))
    def update(doc):
        editable(doc)
        if doc["ids"] != s["ids"]:
            raise ValueError("La fuente cambió; actualiza el inventario.")
        doc["inventario"] = resultado["dispositivos"]
        doc["inventario_fuentes"] = list(s["ids"])
        doc["inventario_procedencia"] = s["procedencia"]
        doc["inventario_fecha_utc"] = ahora()
    return store.mutate(sid, update)


def vincular_live(store, sid):
    s = store.get(sid)
    if s["modalidad"] != "campo" or not s["alcance"]["sensor"]:
        raise ValueError("El registro en vivo requiere una sesión de campo con IP del sensor.")
    def update(doc):
        editable(doc)
        doc["live"] = True
        doc.pop("captura_controlada", None)
        doc["ids"] = []
        doc["procedencia"] = "real"
    return store.mutate(sid, update)


def _snapshot_live(store, sid):
    """Instantánea de la fuente local elegida; su existencia no acredita sensor activo."""
    root = lab_dir()
    p = root / "live" / "suricata" / "eve.json"
    s = store.get(sid)
    if s.get("captura_controlada"):
        from sensor.client import archivo_captura
        p = archivo_captura(s["captura_controlada"], "suricata/eve.json")
    for ancestor in (root / "live", p.parent, p):
        if ancestor.is_symlink():
            raise ValueError("No se admiten enlaces en la fuente en vivo.")
    if not p.is_file():
        return None
    with p.open("rb") as f:
        data = f.read(MAX_ARTIFACT + 1)
    if len(data) > MAX_ARTIFACT:
        raise ValueError("EVE en vivo supera 32 MiB; exporta un segmento por sesión.")
    aid = store.add(sid, "eve.json", "snapshot_live", data)["id"]
    store.mutate(sid, lambda doc: doc.update(ids=[aid]))
    return aid


def correlacionar_sesion(store, sid, run_id=None, *, _interno=False):
    from simulator.correlacion import correlacionar_eventos
    s = store.get(sid)
    if s["estado"] == "ejecutando" and not _interno:
        raise ValueError("Espera al final de la ejecución antes de recalcular.")
    if s["modalidad"] != "campo" or not s["runs"]:
        raise ValueError("La sesión aún no tiene verificaciones de campo.")
    run = next((r for r in s["runs"] if r["id"] == run_id), None) if run_id else s["runs"][-1]
    if run is None:
        raise ValueError("Ejecución no encontrada en esta sesión.")
    if _interno and (s["estado"] != "ejecutando" or s["runs"][-1]["id"] != run["id"]):
        raise ValueError("La ejecución fue interrumpida antes de correlacionar.")
    def pendiente(estado, motivo):
        result = {"estado": estado, "motivo": motivo, "run_id": run["id"]}
        def update(doc):
            next(r for r in doc["runs"] if r["id"] == run["id"]).update(correlacion=result)
        store.mutate(sid, update)
        return result
    if s["live"]:
        if _snapshot_live(store, sid) is None:
            return pendiente("sin_fuente", "El archivo IDS aún no está disponible.")
        s = store.get(sid)
    if not s["ids"] or not run["alcance"]["sensor"]:
        return pendiente("sin_fuente", "Faltan logs IDS o IP del sensor; no equivale a cero detecciones.")
    if s["procedencia"] != "real":
        return pendiente("procedencia_no_confirmada", "Confirma registros reales para correlacionar campo.")
    start = perf_counter()
    events, warnings = eventos_sesion(store, s)
    if not events:
        return pendiente("sin_registros", "No hay registros IDS interpretables. No equivale a una detección negativa.")
    result = correlacionar_eventos(run["resultados"], events, run["alcance"]["sensor"])
    result.update(estado="calculada", avisos=warnings, run_id=run["id"],
                  fuentes_ids=list(s["ids"]), procesamiento_ms=round((perf_counter() - start) * 1000, 3))
    aid = store.add(sid, "correlacion.json", "correlacion", json_bytes(result))["id"]
    def update(doc):
        for r in doc["runs"]:
            if r["id"] == run["id"]:
                r["correlacion"] = result
                r["correlacion_artifact"] = aid
    store.mutate(sid, update)
    return result


def actualizar_correlacion(store, sid):
    s = store.get(sid)
    if not s["runs"] or s["modalidad"] != "campo":
        raise ValueError("Se requiere una ejecución de campo previa.")
    run_id = s["runs"][-1]["id"]
    def claim(doc):
        editable(doc)
        if doc["runs"][-1]["id"] != run_id:
            raise ValueError("La ejecución cambió; actualiza la selección.")
        doc["estado"] = "ejecutando"
    store.mutate(sid, claim)
    try:
        return correlacionar_sesion(store, sid, run_id, _interno=True)
    finally:
        def release(doc):
            if doc["estado"] == "ejecutando" and doc["runs"][-1]["id"] == run_id:
                doc["estado"] = s["estado"]
        store.mutate(sid, release)


def ejecutar(store, sid, *, confirmado=False, autorizacion=None):
    s = store.get(sid)
    if s.get("demostracion") and s["modalidad"] != "sintetica":
        raise ValueError("La demostración solo admite ejecuciones sintéticas.")
    if s["modalidad"] == "campo" and (confirmado is not True or autorizacion != huella(s)):
        raise ValueError("Se requiere autorización explícita del alcance y plan vigentes.")
    if not s["plan"]:
        raise ValueError("Guarda un plan validado antes de ejecutar.")
    if s["modalidad"] == "campo":
        if not s["alcance"]["destinos"]:
            raise ValueError("No hay dispositivos autorizados.")
        if any(c["id"] not in s["alcance"]["casos"] for c in s["plan"]["casos"]):
            raise ValueError("Plan fuera del alcance autorizado.")
    run_id = str(uuid.uuid4())
    def claim(doc):
        editable(doc)
        if huella(doc) != huella(s):
            raise ValueError("La configuración cambió; vuelve a autorizar.")
        doc["estado"] = "ejecutando"
        doc["runs"].append({"id": run_id, "inicio_utc": ahora(), "estado": "ejecutando",
                            "alcance": doc["alcance"].copy(), "plan": doc["plan"],
                            "autorizacion": {"confirmada": confirmado is True, "huella": huella(doc), "fecha_utc": ahora()},
                            "resultados": [], "correlacion": None})
    store.mutate(sid, claim)
    def propio(doc):
        run = next(r for r in doc["runs"] if r["id"] == run_id)
        if run["estado"] != "ejecutando":
            raise ValueError("Esta ejecución fue interrumpida; no se iniciarán nuevas comprobaciones.")
        return run
    start = perf_counter()
    resultado = None
    referencias_sinteticas = []
    try:
        if s["modalidad"] == "sintetica":
            from simulator.evaluador import ejecutar_plan
            inicio_demo = datetime.fromisoformat(s["demo_inicio_utc"]) if s.get("demostracion") else None
            resultado = ejecutar_plan(s["plan"], conservar_registros=True, inicio=inicio_demo)
            raw = resultado.pop("registros")
            for name, records in (("eve.json", raw["suricata"]), ("zeek_conn.json", raw["zeek"])):
                data = "".join(json.dumps(record) + "\n" for record in records).encode("utf-8")
                referencias_sinteticas.append(store.add(sid, name, "log_sintetico", data)["id"])
            rows = resultado["casos"]
        else:
            from simulator import campo, seguridad_servicios
            rows = []
            for ip in s["alcance"]["destinos"]:
                for case in s["plan"]["casos"]:
                    propio(store.get(sid))
                    code = case["id"]
                    beginning = ahora()
                    port = s["alcance"]["puerto_tls" if code == "CAM-04" else "puerto_http"]
                    try:
                        if code == "CAM-01":
                            row = campo.verificar_conectividad(ip, s["alcance"]["subred"])
                        elif code == "CAM-02":
                            row = campo.verificar_http(ip, s["alcance"]["subred"], port)
                        elif code == "CAM-03":
                            row = seguridad_servicios.verificar_cabeceras(ip, s["alcance"]["subred"], port)
                        elif code == "CAM-04":
                            row = seguridad_servicios.verificar_tls(ip, s["alcance"]["subred"], port)
                        else:
                            raise ValueError("Caso fuera del catálogo.")
                    except (OSError, TimeoutError, ValueError, subprocess.TimeoutExpired) as error:
                        row = {"respuesta": None, "error": type(error).__name__}
                    row.update(destino=ip, caso=code, inicio_utc=beginning, fin_utc=ahora())
                    if code != "CAM-01":
                        row["puerto"] = port
                    rows.append(row)
                    # Persistir progreso parcial; ningún bloqueo SQLite durante la verificación.
                    store.mutate(sid, lambda doc: propio(doc).update(resultados=list(rows)))
            resultado = {"modo": "campo_real", "resultados": rows}
        aid = store.add(sid, "resultados.json", "resultados", json_bytes(resultado))["id"]
        csv_id = store.add(sid, "resultados.csv", "resultados_csv", csv_resultados(rows))["id"]
        def finish(doc):
            run = propio(doc)
            # Mantener la sesión ocupada durante la correlación automática.
            doc["estado"] = "ejecutando" if s["modalidad"] == "campo" else "completada"
            run.update(estado="completada", fin_utc=ahora(), resultados=rows,
                                    resultado=resultado, artifact=aid,
                                    artifact_csv=csv_id,
                                    duracion_ejecucion_ms=round((perf_counter() - start) * 1000, 3))
            if referencias_sinteticas:
                doc.update(ids=referencias_sinteticas, procedencia="sintetica")
                run["fuentes_ids"] = referencias_sinteticas
        store.mutate(sid, finish)
    except BaseException:
        def failed(doc):
            run = next(r for r in doc["runs"] if r["id"] == run_id)
            if run["estado"] == "ejecutando":
                doc["estado"] = "fallida"
                run.update(estado="fallida", fin_utc=ahora())
        store.mutate(sid, failed)
        raise
    if s["modalidad"] == "campo":
        try:
            corr = correlacionar_sesion(store, sid, run_id, _interno=True)
        except (OSError, ValueError, TypeError) as error:
            corr = {"estado": "pendiente", "motivo": f"Evidencia IDS no procesable: {type(error).__name__}"}
        def guardar_corr(doc):
            run = next(r for r in doc["runs"] if r["id"] == run_id)
            if run["estado"] == "completada":
                run.update(correlacion=corr)
                if doc["estado"] == "ejecutando" and doc["runs"][-1]["id"] == run_id:
                    doc["estado"] = "completada"
        store.mutate(sid, guardar_corr)
    if s.get("demostracion"):
        from .demo import actualizar_demo
        return actualizar_demo(store, sid)
    return store.get(sid)


def recuperar_interrumpida(store, sid):
    """Acción manual: solo después de comprobar que la otra pestaña ya no ejecuta."""
    def update(doc):
        if doc["estado"] != "ejecutando":
            raise ValueError("La sesión no está ejecutándose.")
        doc["estado"] = "interrumpida"
        doc["runs"][-1].update(estado="interrumpida", fin_utc=ahora())
    return store.mutate(sid, update)


def metricas(s):
    if not s["runs"]:
        return {"modalidad": s["modalidad"], "ejecuciones": 0}
    r = s["runs"][-1]
    if s["modalidad"] == "sintetica":
        return {"modalidad": "sintetica", "ejecuciones": len(s["runs"]),
                "clasificacion_sintetica": r.get("resultado", {}).get("metricas", {}),
                "deteccion_ids_real": None, "disponibilidad": None,
                "duracion_ejecucion_ms": r.get("duracion_ejecucion_ms")}
    rows = r["resultados"]
    corr = r.get("correlacion") or {}
    respondidas = sum(x.get("respuesta") is True for x in rows)
    muestras = sum(type(x.get("respuesta")) is bool for x in rows)
    return {"modalidad": "campo", "ejecuciones": len(s["runs"]), "comprobaciones": len(rows),
            "con_respuesta": respondidas,
            "sin_respuesta": sum(x.get("respuesta") is False for x in rows),
            "errores": sum(x.get("respuesta") is None for x in rows),
            "muestras_disponibilidad": muestras,
            "disponibilidad_porcentaje": round(100 * respondidas / muestras, 2) if muestras else None,
            "comprobaciones_con_eventos_ids": corr.get("con_eventos") if corr.get("estado") == "calculada" else None,
            "comprobaciones_con_alerta_ids": corr.get("con_alertas") if corr.get("estado") == "calculada" else None,
            "alertas_ids_observadas": corr.get("alertas_unicas") if corr.get("estado") == "calculada" else None,
            "precision_sintetica": None, "tasa_deteccion_general": None,
            "procesamiento_correlacion_ms": corr.get("procesamiento_ms"),
            "duracion_ejecucion_ms": r.get("duracion_ejecucion_ms")}


def csv_metricas(s):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["metrica", "valor", "unidad", "numerador", "denominador", "origen"])
    m = metricas(s)
    ratios = {}
    if s["modalidad"] == "sintetica" and s["runs"]:
        c = m.get("clasificacion_sintetica", {})
        vp, vn, fp, fn = (c.get(k, 0) for k in ("VP", "VN", "FP", "FN"))
        ratios = {"precision": (vp, vp + fp), "tasa_deteccion": (vp, vp + fn),
                  "exactitud": (vp + vn, vp + vn + fp + fn), "falsos_positivos": (fp, fp + vn)}
    origen = "Registros sintéticos · última ejecución" if s["modalidad"] == "sintetica" else "Verificación de campo/correlación · última ejecución"
    for k, value in metricas(s).items():
        if isinstance(value, dict):
            for sub, v in value.items():
                num, den = ratios.get(sub, ("N/D", "N/D"))
                writer.writerow([f"{k}.{sub}", "N/D" if v is None else v, "%" if sub in ratios else "ms" if sub.endswith("ms") else "conteo", num, den, origen])
        else:
            num, den = (m.get("con_respuesta", "N/D"), m.get("muestras_disponibilidad", "N/D")) if k == "disponibilidad_porcentaje" else ("N/D", "N/D")
            writer.writerow([k, "N/D" if value is None else value, "%" if k.endswith("porcentaje") else "ms" if k.endswith("ms") else "conteo" if isinstance(value, (int, float)) else "categoría", num, den, origen])
    return buf.getvalue().encode("utf-8-sig")


def csv_resultados(rows):
    buf = io.StringIO()
    keys = sorted({key for row in rows for key in row})
    writer = csv.DictWriter(buf, fieldnames=keys)
    writer.writeheader()
    for row in rows:
        safe = {}
        for k, v in row.items():
            if isinstance(v, (list, dict)):
                v = json.dumps(v, ensure_ascii=False)
            if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")):
                v = "'" + v
            safe[k] = v
        writer.writerow(safe)
    return buf.getvalue().encode("utf-8-sig")
