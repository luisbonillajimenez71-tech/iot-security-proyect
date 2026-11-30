"""Planificacion de simulaciones seguras mediante IA."""

import json
from time import perf_counter

from simulator.escenarios import (
    listar_escenarios,
    obtener_escenario,
)


def validar_plan(plan, cantidad):
    if not isinstance(plan, dict):
        raise ValueError("Formato de plan invalido.")

    casos = plan.get("casos")

    if not isinstance(casos, list):
        raise ValueError("Lista de casos invalida.")

    if len(casos) != cantidad:
        raise ValueError("Cantidad de casos incorrecta.")

    resultado = []

    for numero, caso in enumerate(casos, start=1):
        if not isinstance(caso, dict):
            raise ValueError("Caso invalido.")

        escenario = obtener_escenario(
            caso.get("escenario")
        )

        resultado.append({
            "case_id": f"CASO-{numero:03d}",
            "escenario": escenario["id"],
            "nombre": escenario["nombre"],
            "categoria": escenario["categoria"],
            "esperado": escenario["esperado"],
            "modo": "offline",
        })

    return resultado


def generar_plan(cantidad=5, complejidad="basica"):
    if type(cantidad) is not int or not 2 <= cantidad <= 20:
        raise ValueError("Cantidad permitida: 2 a 20.")

    if complejidad not in (
        "basica", "intermedia", "avanzada"
    ):
        raise ValueError("Complejidad invalida.")

    from google import genai
    from google.genai import types
    from configuracion import GEMINI_API_KEY, GEMINI_MODEL

    cliente = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=60000
        ),
    )

    solicitud = {
        "cantidad": cantidad,
        "complejidad": complejidad,
        "catalogo": listar_escenarios(),
    }

    instrucciones = """
    Eres un planificador de validaciones defensivas IoT.

    Selecciona escenarios del catalogo proporcionado.
    Incluye casos legitimos y casos de deteccion.
    Genera exactamente la cantidad solicitada.

    Las pruebas utilizan exclusivamente datos sinteticos
    y procesamiento offline.

    No generes comandos, exploits, payloads ejecutables,
    tecnicas de evasion ni instrucciones de ataque.

    Responde exclusivamente con un objeto JSON:
    {"casos": [{"escenario": "SIM-01"}]}

    Puedes repetir identificadores del catalogo.
    """

    inicio = perf_counter()

    respuesta = cliente.models.generate_content(
        model=GEMINI_MODEL,
        contents=json.dumps(
            solicitud,
            ensure_ascii=False
        ),
        config=types.GenerateContentConfig(
            system_instruction=instrucciones,
            response_mime_type="application/json",
            max_output_tokens=4096,
        ),
    )

    segundos = round(
        perf_counter() - inicio, 3
    )

    plan = json.loads(respuesta.text or "{}")
    casos = validar_plan(plan, cantidad)

    return {
        "modelo": GEMINI_MODEL,
        "complejidad": complejidad,
        "cantidad": cantidad,
        "segundos_generacion": segundos,
        "modo": "simulacion_offline",
        "casos": casos,
    }
