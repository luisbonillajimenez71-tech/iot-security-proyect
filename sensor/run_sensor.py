"""Punto de entrada aislado instalado por root; no importa código de la web."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor.daemon import main

if __name__ == "__main__":
    main()
