"""Evaluacion defensiva de servicios web autorizados."""

import ssl
import socket
import http.client

from datetime import datetime, timezone
from time import perf_counter
from simulator.campo import validar_destino


def verificar_cabeceras(destino, subred, puerto=80):
    ip = validar_destino(destino, subred)

    if puerto not in (80, 8080):
        raise ValueError("Puerto HTTP no permitido.")

    inicio = perf_counter()

    resultado = {
        "prueba": "Cabeceras de seguridad HTTP",
        "destino": ip,
        "puerto": puerto,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "respuesta": False,
        "hallazgos": []
    }

    conexion = http.client.HTTPConnection(
        ip, puerto, timeout=5
    )

    cabeceras = {
        "Content-Security-Policy": "Politica de contenido",
        "X-Content-Type-Options": "Control de tipos MIME",
        "X-Frame-Options": "Proteccion de marcos",
        "Referrer-Policy": "Politica de referencias"
    }

    try:
        conexion.request("HEAD", "/")
        respuesta = conexion.getresponse()

        resultado["respuesta"] = True
        resultado["estado_http"] = respuesta.status

        recibidas = {
            k.lower(): v
            for k, v in respuesta.getheaders()
        }

        resultado["cabeceras_presentes"] = [
            x for x in cabeceras
            if x.lower() in recibidas
        ]

        resultado["cabeceras_ausentes"] = [
            x for x in cabeceras
            if x.lower() not in recibidas
        ]

        for nombre in resultado["cabeceras_ausentes"]:
            resultado["hallazgos"].append(
                f"Revisar aplicabilidad de {nombre}"
            )

    except (OSError, http.client.HTTPException) as error:
        resultado["detalle"] = type(error).__name__

    finally:
        conexion.close()

    resultado["duracion_ms"] = round(
        (perf_counter() - inicio) * 1000, 3
    )

    return resultado


def verificar_tls(destino, subred, puerto=443):
    ip = validar_destino(destino, subred)

    if puerto not in (443, 8443):
        raise ValueError("Puerto TLS no permitido.")

    inicio = perf_counter()

    resultado = {
        "prueba": "Validacion de certificados TLS",
        "destino": ip,
        "puerto": puerto,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "respuesta": False,
        "certificado_validado": False,
        "hallazgos": []
    }

    contexto = ssl.create_default_context()

    try:
        with socket.create_connection(
            (ip, puerto), timeout=5
        ) as conexion:

            resultado["respuesta"] = True

            with contexto.wrap_socket(
                conexion, server_hostname=ip
            ) as segura:

                certificado = segura.getpeercert()

                resultado["certificado_validado"] = True
                resultado["version_tls"] = segura.version()
                resultado["expiracion"] = certificado.get(
                    "notAfter"
                )

    except ssl.SSLCertVerificationError as error:
        resultado["hallazgos"].append(
            "Certificado no validado por el cliente"
        )
        resultado["detalle"] = error.verify_message

    except (OSError, ssl.SSLError) as error:
        resultado["detalle"] = type(error).__name__

    resultado["duracion_ms"] = round(
        (perf_counter() - inicio) * 1000, 3
    )

    return resultado
