import os
from dotenv import load_dotenv

# Cargar las variables del archivo .env
load_dotenv()

# Leer la clave sin mostrarla
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Comprobar si existe
if not OPENAI_API_KEY:
    raise ValueError(
        "No se encontró OPENAI_API_KEY. "
        "Revisa el archivo .env."
    )