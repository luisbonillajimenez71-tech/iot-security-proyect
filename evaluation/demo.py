"""Demostración explícita reproducible: nunca utiliza red, sensores ni Gemini."""
from collections import Counter
from threading import Lock

from . import service
from .store import json_bytes
from simulator.escenarios import ESCENARIOS

INICIO_DEMO = "2026-11-25T14:00:00+00:00"
NOMBRE_DEMO = "Demostración interactiva · datos ficticios"
_inicio = Lock()


def matriz_confusion(resultados):
    counts = Counter(r["resultado"] for r in resultados)
    return {k: counts[k] for k in ("VP", "FN", "FP", "VN")}


def recomendaciones_offline(s):
    m = service.metricas(s)["clasificacion_sintetica"]
    mitigaciones = ["P1 · Revisar y deshabilitar servicios sin cifrar cuando sea aplicable; validar después en laboratorio autorizado.",
                    "P1 · Segmentar dispositivos IoT y restringir comunicaciones al mínimo necesario.",
                    "P2 · Revisar políticas de autenticación, registros y umbrales con una línea base autorizada."]
    if any(r["escenario"] == "SIM-05" and r["resultado"] == "FN" for r in s["runs"][-1]["resultados"]):
        mitigaciones.append("P2 · Revisar qué registros del escenario SIM-05 dejó sin detectar el motor sintético.")
    return {"tipo": "ejemplo_offline_predefinido", "origen": "Datos sintéticos; no generado por IA ni por un sensor real",
            "resumen": "Evaluación offline de escenarios IoT ficticios. No se confirma ningún ataque ni vulnerabilidad real.",
            "evidencia_disponible": f"{m['total']} casos ejecutados localmente; VP={m['VP']}, VN={m['VN']}, FP={m['FP']}, FN={m['FN']}. Las alertas son fabricadas o heurísticas del motor.",
            "riesgos": ["Telnet, FTP y MQTT sin cifrar representan exposición potencial en un entorno real.",
                        "Los avisos fabricados de autenticación y comunicación no confirman un ataque."],
            "recomendaciones_priorizadas": mitigaciones,
            "limitaciones": ["Datos ficticios con fechas fijas e IP de documentación. No se inició ninguna captura.",
                             "La disponibilidad no demuestra vulnerabilidad. No hay vulnerabilidades confirmadas.",
                             "Estas métricas no estiman la eficacia de Suricata/Zeek en una red real."]}


def actualizar_demo(store, sid):
    s = store.get(sid)
    if s["modalidad"] != "sintetica" or not s.get("demostracion") or not s["runs"]:
        raise ValueError("Se requiere una demostración sintética ejecutada.")
    service.generar_inventario_sesion(store, sid)
    s = store.get(sid)
    events, warnings = service.eventos_sesion(store, s)
    if warnings:
        raise ValueError("La demostración debe contener únicamente registros válidos.")
    r = s["runs"][-1]
    relaciones = []
    for indice, caso in enumerate(r["resultados"], 1):
        asociados = [e for e in events if e["src_ip"] == f"192.0.2.{indice}"]
        relaciones.append({"case_id": caso["case_id"], "escenario": caso["escenario"],
                           "eventos_asociados": len(asociados),
                           "alertas_ids_sinteticas": sum(e["type"] in ("alert", "notice") for e in asociados),
                           "origen": "Asociación de registros fabricados; no causalidad real"})
    recomendaciones = recomendaciones_offline(s)
    correlacion = {"estado": "sintetica", "run_id": r["id"], "resultados": relaciones}
    matrix = matriz_confusion(r["resultados"])
    store.add(sid, "correlacion_sintetica.json", "correlacion_sintetica", json_bytes(correlacion))
    store.add(sid, "matriz_confusion.json", "experimento_sintetico", json_bytes(matrix))
    store.add(sid, "recomendaciones_offline.json", "ejemplo_offline", json_bytes(recomendaciones))
    store.add(sid, "metricas_experimentales.json", "metricas_sinteticas", json_bytes(service.metricas(s)))
    store.add(sid, "metricas_detalladas.csv", "metricas_sinteticas", service.csv_metricas(s))
    def update(doc):
        doc["runs"][-1]["correlacion_sintetica"] = correlacion
        doc["recomendaciones_offline"] = recomendaciones
        doc["matriz_confusion"] = matrix
    return store.mutate(sid, update)


def crear_demostracion(store):
    s = store.create(NOMBRE_DEMO, "sintetica")
    sid = s["id"]
    store.mutate(sid, lambda doc: doc.update(demostracion=True, demo_inicio_utc=INICIO_DEMO, demo_version=1))
    service.guardar_plan(store, sid, {"casos": [{"escenario": code} for code in ESCENARIOS]})
    service.ejecutar(store, sid)
    return store.get(sid)


def abrir_demostracion(store):
    """La entrada guiada reaprovecha una demostración interactiva del almacén local."""
    with _inicio:
        for sesion in store.list(NOMBRE_DEMO):
            if sesion.get("demostracion") and sesion["modalidad"] == "sintetica":
                return sesion
        return crear_demostracion(store)
