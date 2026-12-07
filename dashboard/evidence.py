import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import evidencias
iniciar_pagina("Evidencias y métricas", "Resultados, integridad, análisis y exportaciones por sesión.")
evidencias()
