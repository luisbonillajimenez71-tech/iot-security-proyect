import ipaddress
from datetime import datetime, timezone

from core import process


def convertir_fecha(valor):
    if not valor:
        return None

    try:
        fecha = datetime.fromisoformat(
            str(valor).replace("Z", "+00:00")
        )

        if fecha.tzinfo is None:
            return None

        return fecha.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def correlacionar(
    comprobaciones,
    rutas,
    ip_sensor
):
    ip_sensor = str(
        ipaddress.ip_address(ip_sensor)
    )

    eventos, avisos = process(*rutas)

    resultados = []

    for prueba in comprobaciones:
        destino = str(
            ipaddress.ip_address(
                prueba["destino"]
            )
        )

        inicio = convertir_fecha(
            prueba.get("inicio_utc")
        )

        fin = convertir_fecha(
            prueba.get("fin_utc")
        )

        protocolo = {
            "CAM-01": "ICMP",
            "CAM-02": "TCP"
        }.get(prueba.get("caso"))

        relacionados = []

        for evento in eventos:
            fecha = convertir_fecha(
                evento.get("timestamp")
            )

            if not inicio or not fin or not fecha:
                continue

            if not inicio <= fecha <= fin:
                continue

            extremos = {
                evento.get("src_ip"),
                evento.get("dst_ip")
            }

            if extremos != {ip_sensor, destino}:
                continue

            if not protocolo:
                continue

            if str(
                evento.get("protocol", "")
            ).upper() != protocolo:
                continue

            relacionados.append(evento)

        alertas = [
            e for e in relacionados
            if e.get("source") == "suricata"
            and e.get("signature")
        ]

        firmas = sorted({
            e["signature"]
            for e in alertas
        })

        resultados.append({
            "destino": destino,
            "caso": prueba.get("caso"),
            "respuesta": prueba.get("respuesta"),
            "eventos_asociados": len(relacionados),
            "alertas_asociadas": len(alertas),
            "firmas": firmas,
            "trafico_observado": bool(relacionados)
        })

    return {
        "total_comprobaciones": len(resultados),
        "con_eventos": sum(
            x["trafico_observado"]
            for x in resultados
        ),
        "con_alertas": sum(
            x["alertas_asociadas"] > 0
            for x in resultados
        ),
        "resultados": resultados,
        "avisos": avisos
    }
