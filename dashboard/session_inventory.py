import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.ui import iniciar_pagina
from dashboard.workspace import inventario
iniciar_pagina("Inventario IoT", "Direcciones observadas y servicios inferidos de los registros de la sesión.")
inventario()
