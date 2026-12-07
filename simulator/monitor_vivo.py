"""Lectura de metadatos de trafico en tiempo real."""

import os
import re
import ipaddress

from pathlib import Path
from collections import Counter

BASE = Path(
    os.environ.get(
        "LAB_DIR",
        str(Path.home() / "iot-security-lab")
    )
)

DIRECTORIO = BASE / "live"
REGISTRO = DIRECTORIO / "trafico.log"

PATRON = re.compile(
    r"\bIP\s+(\S+)\s+>\s+(\S+):\s*(.*)"
)


def separar_direccion(valor):
    partes = valor.split(".")

    if len(partes) == 5:
        direccion = ".".join(partes[:4])
        puerto = partes[4]
    else:
        direccion = valor
        puerto = None

    try:
        ipaddress.IPv4Address(direccion)
    except ValueError:
        return None, None

    return direccion, puerto


def leer_trafico(limite=500, ruta=None):
    registro = REGISTRO if ruta is None else Path(ruta)
    if not registro.is_file():
        return []

    with registro.open(
        "rb"
    ) as archivo:
        archivo.seek(0, 2)
        tamano = archivo.tell()
        archivo.seek(max(0, tamano - 262144))

        texto = archivo.read().decode(
            "utf-8", errors="replace"
        )

    resultados = []

    for linea in texto.splitlines()[-limite:]:
        coincidencia = PATRON.search(linea)

        if not coincidencia:
            continue

        origen, destino, detalle = (
            coincidencia.groups()
        )

        ip_origen, puerto_origen = (
            separar_direccion(origen)
        )

        ip_destino, puerto_destino = (
            separar_direccion(destino)
        )

        if not ip_origen or not ip_destino:
            continue

        if "ICMP" in detalle:
            protocolo = "ICMP"
        elif "Flags [" in detalle or detalle.lower().startswith("tcp"):
            protocolo = "TCP"
        elif "UDP" in detalle:
            protocolo = "UDP"
        else:
            protocolo = "Otro"

        resultados.append({
            "hora": " ".join(linea.split()[:2]),
            "origen": ip_origen,
            "destino": ip_destino,
            "puerto_origen": puerto_origen,
            "puerto_destino": puerto_destino,
            "protocolo": protocolo
        })

    return resultados


def resumir_trafico(eventos):
    dispositivos = set()

    for evento in eventos:
        dispositivos.add(evento["origen"])
        dispositivos.add(evento["destino"])

    return {
        "paquetes": len(eventos),
        "direcciones": len(dispositivos),
        "protocolos": dict(Counter(
            e["protocolo"] for e in eventos
        )),
        "origenes": dict(Counter(
            e["origen"] for e in eventos
        ))
    }
