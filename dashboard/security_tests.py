import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import pruebas
iniciar_pagina("Pruebas de seguridad", "Simulación sintética y verificaciones de campo con planes validados.", "Modalidades separadas")
pruebas()
