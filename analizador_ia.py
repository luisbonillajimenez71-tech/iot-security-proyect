"""Análisis defensivo opcional. Ningún cliente ni archivo de entorno al importar."""
import json
from evaluation.privacy import sanitizar


def analizar_evento(evento, modelo=None):
    # Construir la lista permitida antes de cargar credenciales o usar un proveedor.
    seguro = sanitizar(evento)
    try:
        from google import genai
        from google.genai import types
        from configuracion import credenciales
        clave, configurado = credenciales()
        cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=60000))
        try:
            respuesta = cliente.models.generate_content(
                model=modelo or configurado,
                contents=json.dumps(seguro, ensure_ascii=False),
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "Analiza en español el resumen agregado y su contexto explícito. Distingue datos sintéticos, "
                        "registros históricos y resultados de campo. Una alerta sintética nunca es un ataque real. "
                        "Disponibilidad de ICMP, HTTP o TCP/TLS no es evidencia de vulnerabilidad. Las alertas IDS "
                        "son indicios sin confirmación, no ataques probados. Esta plataforma no confirma vulnerabilidades; "
                        "no conviertas ausencia de confirmación en prueba de ausencia. No afirmes causalidad. "
                        "Responde con cinco secciones Markdown: ## Resumen, ## Evidencia disponible, ## Riesgos, "
                        "## Recomendaciones priorizadas, ## Limitaciones. Prioriza mitigaciones defensivas y formas "
                        "de verificación no destructivas. No generes comandos ejecutables ni apliques cambios."
                    ), max_output_tokens=4096,
                ),
            )
            return respuesta.text or ""
        finally:
            cliente.close()
    except Exception as error:
        code = getattr(error, "code", None)
        if code in (401, 403):
            return "Error: credencial no autorizada; revisa la configuración de IA."
        if code == 429:
            return "Error: cuota de IA alcanzada; vuelve a intentar más tarde."
        if code == 404:
            return "Error: modelo de IA no disponible."
        return "Error: IA no disponible; revisa credencial, modelo y conectividad autorizada."
