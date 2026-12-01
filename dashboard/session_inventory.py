import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import inventario
iniciar_pagina("Inventario IoT", "Evidencia e inventario conectados al alcance de cada sesión.", "Inventario de sesión")
inventario()
