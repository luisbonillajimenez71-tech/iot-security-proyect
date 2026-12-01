"""Verificaciones controladas de conectividad y servicios."""

import ipaddress
import subprocess
import http.client
import platform

from datetime import datetime, timezone
from time import perf_counter


REDES_PRIVADAS = [
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
]


def validar_destino(destino, subred):
    ip = ipaddress.IPv4Address(destino)
    red = ipaddress.IPv4Network(subred, strict=False)

    if not any(red.subnet_of(r) for r in REDES_PRIVADAS):
        raise ValueError("Se requiere una subred privada.")

    if ip not in red:
        raise ValueError("Destino fuera del alcance autorizado.")

    if red.prefixlen <= 30 and ip in (
        red.network_address,
        red.broadcast_address
    ):
        raise ValueError("Direccion de host invalida.")

    return str(ip)


def verificar_conectividad(destino, subred):
    ip = validar_destino(destino, subred)
    inicio = perf_counter()

    argumentos = ["ping", "-n", "2", "-w", "2000", ip] if platform.system() == "Windows" else ["ping", "-c", "2", "-W", "2", ip]
    proceso = subprocess.run(
        argumentos,
        capture_output=True,
        text=True,
        timeout=10
    )

    return {
        "prueba": "Conectividad ICMP",
        "destino": ip,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "respuesta": proceso.returncode == 0,
        "duracion_ms": round(
            (perf_counter() - inicio) * 1000, 3
        )
    }


def verificar_http(destino, subred, puerto):
    ip = validar_destino(destino, subred)

    if puerto not in (80, 8080):
        raise ValueError("Puerto HTTP no permitido.")

    inicio = perf_counter()

    conexion = http.client.HTTPConnection(
        ip, puerto, timeout=5
    )

    resultado = {
        "prueba": "Verificacion HTTP",
        "destino": ip,
        "puerto": puerto,
        "fecha": datetime.now(timezone.utc).isoformat()
    }

    try:
        conexion.request("GET", "/")
        respuesta = conexion.getresponse()

        resultado["estado_http"] = respuesta.status
        resultado["respuesta"] = True

    except (OSError, http.client.HTTPException):
        resultado["estado_http"] = None
        resultado["respuesta"] = False

    finally:
        conexion.close()

    resultado["duracion_ms"] = round(
        (perf_counter() - inicio) * 1000, 3
    )

    return resultado
