"""Transporte de Gemini bajo demanda con errores públicos sin datos del proveedor."""
from importlib import import_module
import json


class ErrorGemini(ValueError):
    def __init__(self, motivo, mensaje):
        self.motivo = motivo
        super().__init__(mensaje)


def error_publico(error):
    codigo = str(getattr(error, "code", ""))
    estado = getattr(error, "status", None)
    detalles = getattr(error, "details", None)
    if isinstance(detalles, dict):
        cuerpo = detalles.get("error", detalles)
        detalles = cuerpo.get("details") if isinstance(cuerpo, dict) else None
    razones = {d.get("reason") for d in detalles if isinstance(d, dict) and isinstance(d.get("reason"), str)} if isinstance(detalles, list) else set()
    if codigo in ("401", "403") or estado in ("UNAUTHENTICATED", "PERMISSION_DENIED") or any(r.startswith("API_KEY_") for r in razones):
        return ErrorGemini("credencial", "Gemini rechazó la credencial o sus permisos. Revisa la clave y su acceso a la API.")
    if codigo == "404" or estado == "NOT_FOUND":
        return ErrorGemini("modelo", "El modelo configurado no está disponible para esta credencial o API. Revisa GEMINI_MODEL.")
    if codigo == "429" or estado == "RESOURCE_EXHAUSTED":
        return ErrorGemini("cuota", "Gemini alcanzó un límite de cuota o frecuencia. Revisa los límites del proyecto o inténtalo más tarde.")
    if isinstance(error, TimeoutError) or codigo in ("408", "504") or estado == "DEADLINE_EXCEEDED":
        return ErrorGemini("timeout", "Gemini no respondió dentro del tiempo de espera. Revisa la conexión y vuelve a consultar.")
    if codigo in ("500", "502", "503") or estado in ("INTERNAL", "UNAVAILABLE"):
        return ErrorGemini("servicio", "Gemini no pudo atender la solicitud en este momento. Vuelve a consultar más tarde.")
    if codigo == "400":
        return ErrorGemini("solicitud", "Gemini rechazó la solicitud. Revisa la configuración del modelo y del proyecto.")
    # El SDK selecciona el cliente HTTP según la instalación.
    for backend in ("httpx2", "httpx"):
        try:
            http = import_module(backend)
        except ImportError:
            continue
        if isinstance(error, http.TimeoutException):
            return error_publico(TimeoutError())
        if isinstance(error, http.RequestError):
            error = ConnectionError()
            break
    if isinstance(error, OSError):
        return ErrorGemini("conexion", "No se pudo establecer conexión con Gemini. Revisa Internet, el proxy o la red autorizada.")
    return ErrorGemini("desconocido", "No se pudo completar la consulta a Gemini. Revisa su configuración o inténtalo de nuevo.")


def solicitar_texto(solicitud, instrucciones, max_tokens, *, modelo=None, formato=None, timeout=60000):
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        raise ErrorGemini("sdk", "El SDK de Gemini no está instalado. Instala las dependencias del proyecto.") from None
    from configuracion import credenciales, validar_modelo
    try:
        clave, configurado = credenciales()
    except (ValueError, OSError, ImportError):
        raise ErrorGemini("credencial", "Gemini requiere una credencial válida. Configura la clave para el proceso de la aplicación.") from None
    try:
        elegido = validar_modelo(modelo or configurado)
    except ValueError:
        raise ErrorGemini("modelo", "El identificador del modelo no es válido. Revisa GEMINI_MODEL.") from None

    cliente = None
    try:
        cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(
            timeout=timeout, retry_options=types.HttpRetryOptions(attempts=1)))
        respuesta = cliente.models.generate_content(
            model=elegido, contents=json.dumps(solicitud, ensure_ascii=False, allow_nan=False),
            config=types.GenerateContentConfig(system_instruction=instrucciones,
                                              response_mime_type=formato, max_output_tokens=max_tokens),
        )
        texto = (respuesta.text or "").strip()
    except Exception as error:
        raise error_publico(error) from None
    finally:
        if cliente is not None:
            try:
                cliente.close()
            except Exception:
                pass  # Un error de cierre no debe divulgar datos ni ocultar el resultado.
    if not texto:
        raise ErrorGemini("respuesta", "Gemini devolvió una respuesta vacía. Vuelve a consultar.")
    return texto, elegido


def solicitar_json(solicitud, instrucciones, max_tokens):
    texto, modelo = solicitar_texto(solicitud, instrucciones, max_tokens, formato="application/json")
    try:
        return json.loads(texto), modelo
    except json.JSONDecodeError:
        raise ErrorGemini("respuesta", "Gemini no devolvió un plan JSON válido. Reintenta o usa el plan manual.") from None


def comprobar_conectividad():
    """Comprueba generación con el modelo configurado, sin leer sesiones ni registros."""
    _, modelo = solicitar_texto({"prueba": "ficticia", "figuras": 2},
                                 "Es una prueba de conectividad. Responde solamente OK.", 256, timeout=15000)
    return modelo
