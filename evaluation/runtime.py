"""Diagnóstico local: nunca ejecuta sensores, carga .env ni comprueba Internet."""
import importlib.util
import importlib.metadata
import os
import platform
import shutil

from .store import lab_dir


def diagnostico():
    tools = {n: shutil.which(n) for n in ("suricata", "zeek", "tcpdump", "ping", "bash", "sudo", "ip", "timeout", "flock")}
    if tools["zeek"] is None and platform.system() == "Linux":
        from pathlib import Path
        zeek = Path("/opt/zeek/bin/zeek")
        tools["zeek"] = str(zeek) if zeek.is_file() and os.access(zeek, os.X_OK) else None
    packages = {}
    for name in ("streamlit", "pandas", "plotly", "google-genai", "python-dotenv"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    sdk = packages["google-genai"] is not None
    base = lab_dir()
    rutas = []
    for nombre in ("export", "live", "evaluations"):
        ruta = base / nombre
        rutas.append({"Directorio": nombre, "Ruta": str(ruta), "Existe": ruta.is_dir(),
                      "Legible": os.access(ruta, os.R_OK), "Escribible": os.access(ruta, os.W_OK)})
    return {"plataforma": platform.system(), "python": platform.python_version(), "rutas": rutas,
            "lab_dir": str(lab_dir()), "herramientas": tools, "paquetes": packages,
            "captura_disponible": platform.system() == "Linux" and all(tools[n] for n in ("tcpdump", "suricata", "bash", "sudo", "ip", "timeout", "flock")),
            "ia": "Configurada en el proceso; credencial no verificada" if sdk and bool(os.getenv("GEMINI_API_KEY"))
                  else "SDK ausente" if not sdk else "Sin clave en el proceso; .env no inspeccionado",
            "permisos_captura": "No comprobados; no se ejecutaron comandos privilegiados"}
