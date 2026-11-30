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


def generar_plan_campo(permitidos):
    from google import genai
    from google.genai import types
    from configuracion import GEMINI_API_KEY, GEMINI_MODEL

    if not permitidos or any(
        x not in CATALOGO for x in permitidos
    ):
        raise ValueError("Catalogo no valido.")

    cliente = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=60000)
    )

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

    respuesta = cliente.models.generate_content(
        model=GEMINI_MODEL,
        contents=json.dumps(solicitud),
        config=types.GenerateContentConfig(
            system_instruction=instrucciones,
            response_mime_type="application/json",
            max_output_tokens=1024
        )
    )

    datos = json.loads(respuesta.text or "{}")
    casos = datos.get("casos")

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
