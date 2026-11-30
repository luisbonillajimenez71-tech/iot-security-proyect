"""Inventario defensivo basado en registros de red."""

import ipaddress
from collections import defaultdict

from core import process


PUERTOS = {
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    53: "DNS",
    80: "HTTP",
    443: "HTTPS",
    445: "SMB",
    554: "RTSP",
    1883: "MQTT",
    2323: "Telnet alternativo",
    5353: "mDNS",
    5683: "CoAP",
    8080: "HTTP alternativo",
    8883: "MQTT TLS",
}


def generar_inventario(rutas, subred):
    red = ipaddress.IPv4Network(
        subred, strict=False
    )

    eventos, avisos = process(*rutas)

    equipos = defaultdict(lambda: {
        "eventos": 0,
        "alertas_ids": 0,
        "protocolos": set(),
        "puertos_destino": set(),
        "servicios_posibles": set(),
        "firmas": set(),
        "comunicaciones": set()
    })

    def pertenece(valor):
        try:
            ip = ipaddress.IPv4Address(valor)

            return (
                ip in red
                and not ip.is_multicast
                and (
                    red.prefixlen > 30
                    or ip not in (
                        red.network_address,
                        red.broadcast_address
                    )
                )
            )

        except (ValueError, TypeError):
            return False

    for evento in eventos:
        origen = evento.get("src_ip")
        destino = evento.get("dst_ip")
        protocolo = evento.get("protocol")
        puerto = evento.get("dst_port")

        for ip in {origen, destino}:
            if not pertenece(ip):
                continue

            equipo = equipos[ip]
            equipo["eventos"] += 1

            otro = destino if ip == origen else origen

            if otro:
                equipo["comunicaciones"].add(otro)

            if protocolo:
                equipo["protocolos"].add(protocolo)

            if evento.get("type") == "alert":
                equipo["alertas_ids"] += 1

                firma = evento.get("signature")

                if firma:
                    equipo["firmas"].add(firma)

        if pertenece(destino) and puerto is not None:
            equipos[destino]["puertos_destino"].add(puerto)

            if puerto in PUERTOS:
                equipos[destino]["servicios_posibles"].add(
                    PUERTOS[puerto]
                )

    resultado = []

    for ip, datos in equipos.items():
        resultado.append({
            "ip": ip,
            "eventos": datos["eventos"],
            "alertas_ids": datos["alertas_ids"],
            "protocolos": sorted(datos["protocolos"]),
            "puertos_destino": sorted(
                datos["puertos_destino"]
            ),
            "servicios_posibles": sorted(
                datos["servicios_posibles"]
            ),
            "firmas": sorted(datos["firmas"]),
            "comunicaciones": len(
                datos["comunicaciones"]
            )
        })

    resultado.sort(
        key=lambda x: ipaddress.IPv4Address(x["ip"])
    )

    return {
        "subred": str(red),
        "total_dispositivos": len(resultado),
        "total_eventos": len(eventos),
        "dispositivos": resultado,
        "avisos": avisos
    }
