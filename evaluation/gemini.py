"""Transporte opcional de planes JSON. Errores públicos sin texto del proveedor."""
import json


def solicitar_json(solicitud, instrucciones, max_tokens):
    cliente = None
    try:
        from google import genai
        from google.genai import types
        from configuracion import credenciales
        clave, modelo = credenciales()
        cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=60000))
        respuesta = cliente.models.generate_content(
            model=modelo, contents=json.dumps(solicitud, ensure_ascii=False),
            config=types.GenerateContentConfig(system_instruction=instrucciones,
                                              response_mime_type="application/json", max_output_tokens=max_tokens),
        )
        texto = respuesta.text or ""
    except Exception:
        raise ValueError("No se pudo generar el plan con IA. Revisa SDK, credencial, modelo y conectividad autorizada; puedes usar un plan manual.") from None
    finally:
        if cliente is not None:
            try:
                cliente.close()
            except Exception:
                pass  # Un error de cierre no debe divulgar datos ni ocultar el resultado.
    try:
        return json.loads(texto), modelo
    except (ValueError, TypeError):
        raise ValueError("La IA no devolvió un plan JSON válido; no se ejecutó ningún caso.") from None
