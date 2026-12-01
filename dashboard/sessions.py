import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import sesiones
iniciar_pagina("Sesiones de evaluación", "Alcance, procedencia e historial persistente por entorno.", "Evaluación")
sesiones()
