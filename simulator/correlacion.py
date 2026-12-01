import ipaddress
from datetime import datetime, timezone, timedelta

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
    eventos, avisos = process(*rutas)
    resultado = correlacionar_eventos(comprobaciones, eventos, ip_sensor)
    resultado["avisos"] = avisos
    return resultado


def correlacionar_eventos(comprobaciones, eventos, ip_sensor):
    ip_sensor = str(
        ipaddress.ip_address(ip_sensor)
    )

    resultados = []
    alertas_unicas = set()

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
        if inicio is None or fin is None or fin < inicio:
            raise ValueError("Cada comprobación requiere un intervalo válido con zona horaria.")

        protocolo = {
            "CAM-01": "ICMP",
            "CAM-02": "TCP",
            "CAM-03": "TCP",
            "CAM-04": "TCP",
        }.get(prueba.get("caso"))
        if protocolo is None:
            raise ValueError("Caso de campo no soportado por el correlador.")
        puerto = prueba.get("puerto", 443 if prueba.get("caso") == "CAM-04" else 80)

        relacionados = []

        for evento in eventos:
            fecha = convertir_fecha(
                evento.get("timestamp")
            )

            if not inicio or not fin or not fecha:
                continue

            details = evento.get("details") or {}
            fin_evento = convertir_fecha(details.get("end"))
            if fin_evento is None:
                duracion = details.get("duration", 0)
                duracion = duracion if isinstance(duracion, (int, float)) and 0 <= duracion <= 86400 else 0
                fin_evento = fecha + timedelta(seconds=duracion)
            if fecha > fin or fin_evento < inicio:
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

            if protocolo == "TCP":
                puerto_servidor = evento.get("dst_port") if evento.get("dst_ip") == destino else evento.get("src_port")
                if puerto_servidor != puerto:
                    continue

            relacionados.append(evento)

        alertas = [
            e for e in relacionados
            if (e.get("source") == "suricata" or e.get("type") == "notice")
            and e.get("signature")
        ]
        alertas_unicas.update(e.get("id") or repr(sorted(e.items())) for e in alertas)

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
        "alertas_unicas": len(alertas_unicas),
        "avisos": [],
    }
