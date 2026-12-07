"""Lectura local de alertas recientes de Suricata."""

import json
import os

from pathlib import Path
from collections import Counter

BASE = Path(
    os.environ.get(
        "LAB_DIR",
        str(Path.home() / "iot-security-lab")
    )
)

REGISTRO_IDS = BASE / "live" / "suricata" / "eve.json"


def leer_alertas(limite=100, ruta=None):
    registro = REGISTRO_IDS if ruta is None else Path(ruta)
    if not registro.is_file():
        return []

    limite = max(1, min(int(limite), 1000))

    with registro.open("rb") as archivo:
        archivo.seek(0, 2)
        tamano = archivo.tell()

        inicio = max(0, tamano - 2097152)
        archivo.seek(inicio)

        if inicio:
            archivo.readline()

        contenido = archivo.read()

    alertas = []

    for linea in contenido.splitlines():
        try:
            evento = json.loads(linea)
        except (ValueError, UnicodeError):
            continue

        if not isinstance(evento, dict) or evento.get("event_type") != "alert":
            continue

        alerta = evento.get("alert", {})
        if not isinstance(alerta, dict) or not isinstance(alerta.get("signature", ""), str):
            continue

        alertas.append({
            "fecha": evento.get("timestamp"),
            "origen": evento.get("src_ip"),
            "destino": evento.get("dest_ip"),
            "puerto": evento.get("dest_port"),
            "protocolo": evento.get("proto"),
            "firma": alerta.get("signature"),
            "sid": alerta.get("signature_id"),
            "categoria": alerta.get("category"),
            "severidad": alerta.get("severity")
        })

    return alertas[-limite:]


def resumir_alertas(alertas):
    return {
        "total": len(alertas),
        "por_severidad": dict(Counter(
            str(x["severidad"]) for x in alertas
        )),
        "por_firma": dict(Counter(
            x["firma"] for x in alertas
        ))
    }
