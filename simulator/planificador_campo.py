"""Planificacion asistida de verificaciones de campo."""

import json
from time import perf_counter

CATALOGO = {
    "CAM-01": {
        "nombre": "Conectividad ICMP",
        "objetivo": "Comprobar disponibilidad de red"
    },
    "CAM-02": {
        "nombre": "Disponibilidad HTTP",
        "objetivo": "Comprobar respuesta de un servicio web"
    }
}

CATALOGO.update({
    "CAM-03": {
        "nombre": "Cabeceras de seguridad HTTP",
        "objetivo": "Evaluar controles HTTP aplicables"
    },
    "CAM-04": {
        "nombre": "Validacion de certificados TLS",
        "objetivo": "Comprobar confianza del certificado"
    }
})


def validar_plan_campo(datos, permitidos):
    if not isinstance(datos, dict) or set(datos) != {"casos"}:
        raise ValueError("Se requiere exclusivamente una lista de casos.")
    casos = datos["casos"]
    if not isinstance(casos, list) or not casos or len(casos) > len(CATALOGO):
        raise ValueError("Plan inválido.")
    if any(type(c) is not str or c not in CATALOGO or c not in permitidos for c in casos):
        raise ValueError("Verificación no permitida.")
    if len(set(casos)) != len(casos):
        raise ValueError("Verificaciones duplicadas.")
    return [{"id": c, **CATALOGO[c]} for c in casos]


def generar_plan_campo(permitidos):
    if not permitidos or any(
        x not in CATALOGO for x in permitidos
    ):
        raise ValueError("Catalogo no valido.")

    from evaluation.gemini import solicitar_json

    solicitud = {
        "catalogo": {
            x: CATALOGO[x] for x in permitidos
        }
    }

    instrucciones = """
    Eres un planificador de validaciones defensivas IoT.
    Selecciona exclusivamente verificaciones del catalogo.
    No generes comandos, exploits ni instrucciones de ataque.
    Ordena las verificaciones seleccionadas y explica su objetivo.
    No repitas identificadores.
    Responde exclusivamente con JSON:
    {"casos": ["CAM-01", "CAM-02"]}
    """

    inicio = perf_counter()

    datos, GEMINI_MODEL = solicitar_json(solicitud, instrucciones, 1024)
    validados = validar_plan_campo(datos, permitidos)
    casos = [c["id"] for c in validados]

    if not isinstance(casos, list) or not casos:
        raise ValueError("Plan invalido.")

    if any(
        not isinstance(x, str) or x not in permitidos
        for x in casos
    ):
        raise ValueError("Verificacion no permitida.")

    if len(set(casos)) != len(casos):
        raise ValueError("Verificaciones duplicadas.")

    return {
        "modelo": GEMINI_MODEL,
        "tiempo_generacion": round(
            perf_counter() - inicio, 3
        ),
        "casos": [
            {"id": x, **CATALOGO[x]}
            for x in casos
        ]
    }
