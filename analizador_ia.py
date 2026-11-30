import json

from google import genai
from google.genai import errors, types

from configuracion import GEMINI_API_KEY

# Crear cliente de Gemini
cliente = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(timeout=60000),
)


def analizar_evento(evento, modelo):
    """
    Analiza un evento de seguridad IoT
    y genera explicaciones y recomendaciones.
    """

    instrucciones = """
    Eres un asistente de análisis defensivo de seguridad IoT.

    Analiza el evento proporcionado y responde en español.

    Incluye:

    1. Explicación del evento.
    2. Posibles riesgos.
    3. Recomendaciones de mitigación concretas, ordenadas por prioridad,
       y cómo verificar que funcionaron.
    4. Limitaciones de la información disponible.

    No afirmes que existe un ataque sin evidencia.
    No inventes información.
    Sé breve.
    Utiliza recomendaciones seguras y autorizadas.
    """

    try:
        respuesta = cliente.models.generate_content(
            model=modelo,
            contents=json.dumps(evento, ensure_ascii=False),
            config=types.GenerateContentConfig(
                system_instruction=instrucciones,
                # El razonamiento del modelo también consume este límite.
                max_output_tokens=4096,
            ),
        )

        return respuesta.text or ""

    except errors.APIError as error:
        if error.code in (401, 403):
            causa = "revisar la clave de Gemini."
        elif error.code == 404:
            causa = "el modelo indicado no está disponible."
        elif error.code == 429:
            causa = "se alcanzó un límite de solicitudes."
        else:
            causa = "Gemini rechazó la solicitud."
        return f"Error {error.code}: {causa} {error.message or ''}"

    except Exception as error:
        return (
            "Error inesperado durante el análisis: "
            + type(error).__name__
        )
