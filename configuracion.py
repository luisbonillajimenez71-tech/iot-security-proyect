import os
from dotenv import load_dotenv

# Cargar las variables del archivo .env
load_dotenv()

# Leer la clave sin mostrarla
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Comprobar si existe
if not GEMINI_API_KEY:
    raise ValueError(
        "No se encontró GEMINI_API_KEY. "
        "Revisa el archivo .env."
    )
