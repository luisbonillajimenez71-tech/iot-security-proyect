"""DTO de salida cerrado: no transmite IP, firmas, texto libre, entorno ni logs."""
import math
import re
from collections import Counter
import json

from .store import json_bytes

CLASES = ("VP", "VN", "FP", "FN")


def numero(value, maximum=1000000000):
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    return max(0, min(value, maximum))


def contexto_seguro(raw):
    raw = raw if isinstance(raw, dict) else {}
    permitidos = {
        "tipo_datos": {"sinteticos", "historicos", "resultados_campo", "sin_verificar"},
        "registros": {"sinteticos", "historicos", "fuente_local", "sin_fuente", "sin_verificar"},
        "disponibilidad_servicios": {"evaluada", "no_evaluada"},
        "alertas_ids": {"sinteticas", "observadas_sin_confirmar", "no_evaluadas"},
    }
    result = {k: raw.get(k) if isinstance(raw.get(k), str) and raw[k] in values else
              ("no_evaluada" if k == "disponibilidad_servicios" else "no_evaluadas" if k == "alertas_ids" else "sin_verificar")
              for k, values in permitidos.items()}
    result.update(vulnerabilidades_confirmadas=0, confirmacion_vulnerabilidades="no_confirmadas_por_esta_plataforma")
    return result


def sanitizar(evento):
    if not isinstance(evento, dict):
        raise ValueError("El análisis requiere un objeto estructurado.")
    if evento.get("formato") == "resumen_sesion_v1":
        modo = evento.get("modalidad")
        if modo not in ("campo", "sintetica"):
            raise ValueError("Modalidad desconocida.")
        permitidas = {"comprobaciones", "con_respuesta", "sin_respuesta", "errores", "disponibilidad_porcentaje", "muestras_disponibilidad",
                      "comprobaciones_con_eventos_ids", "comprobaciones_con_alerta_ids", "alertas_ids_observadas",
                      "duracion_ejecucion_ms", "procesamiento_correlacion_ms", "VP", "VN", "FP", "FN",
                      "precision", "tasa_deteccion", "exactitud", "falsos_positivos", "procesamiento_promedio_ms", "total"}
        metrics = evento.get("metricas")
        if not isinstance(metrics, dict):
            raise ValueError("Métricas inválidas.")
        estado = evento.get("estado")
        seguro = {"formato": "resumen_sesion_v1", "modalidad": modo,
                "contexto": contexto_seguro(evento.get("contexto")),
                "estado": estado if isinstance(estado, str) and estado in ("completada", "fallida", "interrumpida", "ejecutando", "borrador", "lista") else "no_verificado",
                "metricas": {k: numero(v) for k, v in metrics.items() if k in permitidas}}
        if modo == "sintetica":
            from simulator.escenarios import ESCENARIOS
            escenarios = evento.get("escenarios")
            if isinstance(escenarios, dict):
                seguro["escenarios"] = {codigo: {k: numero(datos.get(k)) for k in CLASES}
                                         for codigo, datos in escenarios.items() if codigo in ESCENARIOS and isinstance(datos, dict)}
        return seguro
    severity = evento.get("severidad")
    protocols = evento.get("protocolos", "")
    ports = evento.get("puertos_de_destino", "")
    if evento.get("formato") == "resumen_evento_v1":
        protocols = ", ".join(p for p in protocols if isinstance(p, str)) if isinstance(protocols, list) else ""
        puertos = evento.get("puertos")
        ports = ", ".join(str(p) for p in puertos if type(p) is int) if isinstance(puertos, list) else ""
    seguro = {"formato": "resumen_evento_v1",
            "contexto": contexto_seguro(evento.get("contexto")),
            "severidad": severity if isinstance(severity, str) and severity in ("Alta", "Media", "Baja", "Info") else "No clasificada",
            "cantidad": numero(evento.get("cantidad", evento.get("cantidad_de_eventos"))),
            "protocolos": [p for p in ("TCP", "UDP", "ICMP", "HTTP", "TLS")
                           if isinstance(protocols, str) and p in protocols.upper().split(", ")],
            "puertos": [int(p) for p in ports.split(",") if re.fullmatch(r"\s*\d{1,5}\s*", p) and 0 <= int(p) <= 65535][:30]
                       if isinstance(ports, str) else []}
    if seguro["contexto"]["tipo_datos"] == "sinteticos":
        from simulator.escenarios import ESCENARIOS
        categoria = evento.get("categoria", evento.get("tipo"))
        if isinstance(categoria, str) and categoria in {c["categoria"] for c in ESCENARIOS.values()}:
            seguro["categoria"] = categoria
    return seguro


def resumen_sesion(s, ejecucion=None):
    from .service import metricas
    historica = False
    if ejecucion is not None:
        r = next((r for r in s["runs"] if r["id"] == ejecucion), None)
        if r is None:
            raise ValueError("La ejecución seleccionada no pertenece a la sesión.")
        historica = r is not s["runs"][-1]
        s = {**s, "runs": [r], "estado": r["estado"]}
    m = metricas(s)
    flat = {k: v for k, v in m.items() if type(v) in (int, float) or v is None}
    flat.update(m.get("clasificacion_sintetica", {}))
    synthetic = s["modalidad"] == "sintetica"
    corr = s["runs"][-1].get("correlacion") if s["runs"] else None
    correlacionada = bool(corr and corr.get("estado") == "calculada")
    fuente_sintetica = synthetic or not historica and s.get("procedencia") == "sintetica"
    if fuente_sintetica:
        registros = "sinteticos"
    elif historica:
        registros = "historicos" if correlacionada else "sin_verificar"
    else:
        registros = "fuente_local" if s["live"] else "historicos" if s["ids"] else "sin_fuente"
    contexto = {"tipo_datos": "sinteticos" if synthetic else "resultados_campo",
                "registros": registros,
                "disponibilidad_servicios": "evaluada" if not synthetic and m.get("muestras_disponibilidad", 0) else "no_evaluada",
                "alertas_ids": "sinteticas" if fuente_sintetica else "observadas_sin_confirmar" if correlacionada else "no_evaluadas"}
    dto = {"formato": "resumen_sesion_v1", "modalidad": s["modalidad"], "estado": s["estado"], "metricas": flat, "contexto": contexto}
    if synthetic and s["runs"]:
        from simulator.escenarios import ESCENARIOS
        grupos = {}
        for caso in s["runs"][-1]["resultados"]:
            codigo, resultado = caso.get("escenario"), caso.get("resultado")
            if codigo in ESCENARIOS and resultado in CLASES:
                grupos.setdefault(codigo, Counter())[resultado] += 1
        dto["escenarios"] = {codigo: {k: c[k] for k in CLASES} for codigo, c in grupos.items()}
    return sanitizar(dto)


def analizar_sesion(store, sid, ejecucion=None):
    s = store.get(sid)
    if not s["runs"] or s["estado"] == "ejecutando":
        raise ValueError("Se requieren resultados terminados antes de analizar.")
    ejecucion = ejecucion or s["runs"][-1]["id"]
    return guardar_analisis(store, sid, resumen_sesion(s, ejecucion), ejecucion=ejecucion)


def nombre_analisis(ejecucion, hallazgo=None):
    if ejecucion is not None and (not isinstance(ejecucion, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", ejecucion)):
        raise ValueError("Identificador de ejecución no válido.")
    if hallazgo is not None:
        if not isinstance(hallazgo, str) or not re.fullmatch(r"[a-f0-9]{64}", hallazgo):
            raise ValueError("Identificador de hallazgo no válido.")
        return f"gemini-hallazgo-{ejecucion or 'sin-ejecucion'}-{hallazgo}.json"
    if ejecucion is None:
        raise ValueError("Selecciona una ejecución para analizar la sesión.")
    return f"gemini-sesion-{ejecucion}.json"


def guardar_analisis(store, sid, dto, *, ejecucion, hallazgo=None, modelo=None):
    from analizador_ia import analizar_con_modelo
    nombre = nombre_analisis(ejecucion, hallazgo)
    if ejecucion and not any(r["id"] == ejecucion for r in store.get(sid)["runs"]):
        raise ValueError("La ejecución seleccionada no pertenece a la sesión.")
    dto = sanitizar(dto)
    respuesta, usado = analizar_con_modelo(dto, modelo)
    documento = {"version": 1, "proveedor": "gemini", "modelo": usado, "sesion": sid, "ejecucion": ejecucion,
                 "hallazgo": hallazgo, "resumen_sanitizado": dto, "respuesta": respuesta}
    return store.add(sid, nombre, "analisis_ia", json_bytes(documento))


def leer_analisis(store, sid, artefacto):
    if artefacto["tipo"] != "analisis_ia":
        raise ValueError("El artefacto no corresponde a un análisis de Gemini.")
    datos = store.read(sid, artefacto["id"])
    if artefacto["nombre"] == "recomendaciones.txt":
        return {"respuesta": datos.decode("utf-8"), "modelo": None, "ejecucion": None, "hallazgo": None, "legado": True}
    documento = json.loads(datos)
    if (not isinstance(documento, dict) or documento.get("version") != 1 or documento.get("proveedor") != "gemini"
            or documento.get("sesion") != sid or not isinstance(documento.get("respuesta"), str)
            or nombre_analisis(documento.get("ejecucion"), documento.get("hallazgo")) != artefacto["nombre"]):
        raise ValueError("El formato del análisis guardado no es válido.")
    return documento
