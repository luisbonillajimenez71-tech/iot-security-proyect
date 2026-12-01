"""Evaluacion experimental de simulaciones offline."""

import json
import tempfile

from pathlib import Path
from time import perf_counter
from collections import Counter
from datetime import timedelta

from core import process
from simulator.motor import generar_registros


def escribir_jsonl(ruta, registros):
    with ruta.open("w", encoding="utf-8") as archivo:
        for registro in registros:
            archivo.write(json.dumps(registro) + "\n")


def ejecutar_plan(plan, conservar_registros=False, inicio=None):
    casos = plan["casos"]

    if not 1 <= len(casos) <= 50:
        raise ValueError("Cantidad de casos no permitida.")

    resultados = []
    registros = {"suricata": [], "zeek": []}

    for indice, caso in enumerate(casos, 1):
        datos = generar_registros(caso, indice, inicio=inicio + timedelta(minutes=indice - 1) if inicio else None)
        if conservar_registros:
            registros["suricata"].extend(datos["suricata"])
            registros["zeek"].extend(datos["zeek"])

        with tempfile.TemporaryDirectory() as carpeta:
            base = Path(carpeta)

            eve = base / "eve.json"
            zeek = base / "zeek_conn.json"

            escribir_jsonl(eve, datos["suricata"])
            escribir_jsonl(zeek, datos["zeek"])

            inicio_procesamiento = perf_counter()

            eventos, avisos = process(eve, zeek)

            duracion = perf_counter() - inicio_procesamiento

        relevantes = [
            e for e in eventos
            if e["severity"] != "info"
        ]

        detectado = bool(relevantes)
        esperado = datos["esperado"]

        resultado = {
            (True, True): "VP",
            (True, False): "FN",
            (False, True): "FP",
            (False, False): "VN"
        }[(esperado, detectado)]

        resultados.append({
            "modalidad": "sintetica",
            "case_id": datos["case_id"],
            "escenario": datos["escenario"],
            "nombre": datos["nombre"],
            "esperado": esperado,
            "detectado": detectado,
            "resultado": resultado,
            "eventos": len(eventos),
            "alertas": len(relevantes),
            "categorias": sorted({
                e["category"] for e in relevantes
            }),
            "procesamiento_ms": round(duracion * 1000, 3),
            "avisos": avisos
        })

    conteo = Counter(
        r["resultado"] for r in resultados
    )

    vp = conteo["VP"]
    vn = conteo["VN"]
    fp = conteo["FP"]
    fn = conteo["FN"]

    def porcentaje(a, b):
        return round(a / b * 100, 2) if b else None

    reporte = {
        "modo": "simulacion_offline",
        "modelo": plan.get("modelo"),
        "complejidad": plan.get("complejidad"),
        "segundos_generacion": plan.get("segundos_generacion"),
        "metricas": {
            "total": len(resultados),
            "VP": vp,
            "VN": vn,
            "FP": fp,
            "FN": fn,
            "tasa_deteccion": porcentaje(vp, vp + fn),
            "precision": porcentaje(vp, vp + fp),
            "exactitud": porcentaje(vp + vn, len(resultados)),
            "falsos_positivos": porcentaje(fp, fp + vn),
            "procesamiento_promedio_ms": round(
                sum(r["procesamiento_ms"] for r in resultados)
                / len(resultados), 3
            )
        },
        "casos": resultados
    }
    if conservar_registros:
        reporte["registros"] = registros
    return reporte
