"""DTO de salida cerrado: no transmite IP, firmas, texto libre, entorno ni logs."""
import math
import re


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
                      "precision", "tasa_deteccion", "exactitud", "falsos_positivos", "procesamiento_promedio_ms"}
        metrics = evento.get("metricas")
        if not isinstance(metrics, dict):
            raise ValueError("Métricas inválidas.")
        estado = evento.get("estado")
        return {"formato": "resumen_sesion_v1", "modalidad": modo,
                "contexto": contexto_seguro(evento.get("contexto")),
                "estado": estado if isinstance(estado, str) and estado in ("completada", "fallida", "interrumpida", "ejecutando", "borrador", "lista") else "no_verificado",
                "metricas": {k: numero(v) for k, v in metrics.items() if k in permitidas}}
    severity = evento.get("severidad")
    protocols = evento.get("protocolos", "")
    ports = evento.get("puertos_de_destino", "")
    return {"formato": "resumen_evento_v1",
            "contexto": contexto_seguro(evento.get("contexto")),
            "severidad": severity if isinstance(severity, str) and severity in ("Alta", "Media", "Baja", "Info") else "No clasificada",
            "cantidad": numero(evento.get("cantidad_de_eventos")),
            "protocolos": [p for p in ("TCP", "UDP", "ICMP", "HTTP", "TLS")
                           if isinstance(protocols, str) and p in protocols.upper().split(", ")],
            "puertos": [int(p) for p in ports.split(",") if re.fullmatch(r"\s*\d{1,5}\s*", p) and 0 <= int(p) <= 65535][:30]
                       if isinstance(ports, str) else []}


def resumen_sesion(s):
    from .service import metricas
    m = metricas(s)
    flat = {k: v for k, v in m.items() if type(v) in (int, float) or v is None}
    flat.update(m.get("clasificacion_sintetica", {}))
    synthetic = s["modalidad"] == "sintetica"
    corr = s["runs"][-1].get("correlacion") if s["runs"] else None
    contexto = {"tipo_datos": "sinteticos" if synthetic else "resultados_campo",
                "registros": "sinteticos" if synthetic else "fuente_local" if s["live"] else "historicos" if s["ids"] else "sin_fuente",
                "disponibilidad_servicios": "evaluada" if not synthetic and m.get("muestras_disponibilidad", 0) else "no_evaluada",
                "alertas_ids": "sinteticas" if synthetic else "observadas_sin_confirmar" if corr and corr.get("estado") == "calculada" else "no_evaluadas"}
    return sanitizar({"formato": "resumen_sesion_v1", "modalidad": s["modalidad"], "estado": s["estado"], "metricas": flat, "contexto": contexto})


def analizar_sesion(store, sid):
    from analizador_ia import analizar_evento
    from .store import json_bytes
    s = store.get(sid)
    if not s["runs"] or s["estado"] == "ejecutando":
        raise ValueError("Se requieren resultados terminados antes de analizar.")
    dto = resumen_sesion(s)
    respuesta = analizar_evento(dto, None)
    if not respuesta or respuesta.startswith("Error"):
        raise ValueError(respuesta or "La IA no devolvió una respuesta.")
    store.add(sid, "resumen_ia.json", "salida_ia_sanitizada", json_bytes(dto))
    store.add(sid, "recomendaciones.txt", "analisis_ia", respuesta.encode("utf-8"))
    return respuesta
