import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import configuracion
iniciar_pagina("Configuración", "Capacidades reales del entorno, sin pruebas de conectividad ni exposición de claves.", "Diagnóstico local")
configuracion()
