"""Análisis defensivo a partir de resúmenes sanitizados."""
from evaluation.gemini import ErrorGemini, solicitar_texto
from evaluation.privacy import sanitizar


INSTRUCCIONES = (
    "Analiza en español el resumen agregado y su contexto explícito. Distingue datos sintéticos, "
    "registros históricos y resultados de campo. Una alerta sintética nunca es un ataque real. "
    "La disponibilidad de un servicio no es evidencia de vulnerabilidad. Las alertas IDS son indicios. "
    "La plataforma no confirma vulnerabilidades. No afirmes causalidad ni inventes resultados. "
    "Para resultados sintéticos utiliza solo los casos ejecutados, sus conteos y denominadores. "
    "Responde con cinco secciones Markdown: ## Resumen, ## Evidencia disponible, ## Riesgos, "
    "## Recomendaciones priorizadas, ## Limitaciones. Prioriza mitigaciones defensivas y comprobaciones "
    "no destructivas. No generes comandos ejecutables ni apliques cambios. No incluyas enlaces ni imágenes."
)


def analizar_con_modelo(evento, modelo=None):
    return solicitar_texto(sanitizar(evento), INSTRUCCIONES, 4096, modelo=modelo)


def analizar_evento(evento, modelo=None):
    """Mantiene el contrato de texto de las vistas existentes sin sesión."""
    try:
        return analizar_con_modelo(evento, modelo)[0]
    except ErrorGemini as error:
        return f"Error: {error}"
