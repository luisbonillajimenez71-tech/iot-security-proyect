
import json

from openai import (
    OpenAI,
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError
)

from configuracion import OPENAI_API_KEY

# Crear cliente de OpenAI
cliente = OpenAI(api_key=OPENAI_API_KEY)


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
    3. Recomendaciones defensivas.
    4. Limitaciones de la información disponible.

    No afirmes que existe un ataque sin evidencia.
    No inventes información.
    Utiliza recomendaciones seguras y autorizadas.
    """

    try:
        respuesta = cliente.responses.create(
            model=modelo,
            instructions=instrucciones,
            input=json.dumps(evento, ensure_ascii=False),
            max_output_tokens=2500
        )

        return respuesta.output_text

    except AuthenticationError:
        return "Error: revisar la autenticación de OpenAI."

    except RateLimitError:
        return "Error: se alcanzó un límite de solicitudes."

    except APIConnectionError:
        return "Error: no se pudo conectar con OpenAI."

    except APIStatusError:
        return "Error: OpenAI devolvió un error de servicio."

    except Exception as error:
        return (
            "Error inesperado durante el análisis: "
            + type(error).__name__
        )
