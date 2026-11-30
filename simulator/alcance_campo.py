"""Seleccion de dispositivos para pruebas de campo."""

import ipaddress

from dashboard.pruebas_locales import verificar_prueba
from simulator.inventario import generar_inventario
from simulator.campo import validar_destino


def obtener_dispositivos(prueba, subred):
    rutas = verificar_prueba(prueba)

    inventario = generar_inventario(
        rutas, subred
    )

    dispositivos = []

    for equipo in inventario["dispositivos"]:
        try:
            ip = validar_destino(
                equipo["ip"], subred
            )
        except ValueError:
            continue

        dispositivos.append({
            "ip": ip,
            "protocolos": equipo["protocolos"],
            "servicios": equipo["servicios_posibles"],
            "alertas": equipo["alertas_ids"]
        })

    return dispositivos


def validar_seleccion(seleccion, disponibles, subred):
    if not seleccion:
        raise ValueError(
            "Seleccione al menos un dispositivo."
        )

    permitidos = {
        equipo["ip"] for equipo in disponibles
    }

    resultado = []

    for destino in seleccion:
        ip = validar_destino(destino, subred)

        if ip not in permitidos:
            raise ValueError(
                "Dispositivo fuera del inventario seleccionado."
            )

        if ip not in resultado:
            resultado.append(ip)

    return sorted(
        resultado,
        key=ipaddress.IPv4Address
    )
