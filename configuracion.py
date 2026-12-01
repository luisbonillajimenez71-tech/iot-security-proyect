import os
# Importar configuración no lee archivos ni exige una clave.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Comprobar si existe
def credenciales():
    """Solo al solicitar IA explícitamente; no usar para diagnósticos ni arranque."""
    from dotenv import load_dotenv
    from pathlib import Path
    load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
    clave = os.getenv("GEMINI_API_KEY")
    if not clave or clave.lower() in ("tu_clave", "your_api_key", "placeholder"):
        raise ValueError("IA no configurada. Configura una clave válida para habilitar esta acción.")
    return clave, os.getenv("GEMINI_MODEL", GEMINI_MODEL)
