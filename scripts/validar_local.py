"""Validación offline reproducible: sintaxis, importaciones y unittest.

No ejecuta sensores ni proveedores. Solo permite loopback interno requerido por
asyncio/AppTest en Windows; bloquea DNS, red externa, procesos y archivos .env.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def proteger(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes)):
        nombre = str(args[0]).replace("\\", "/").rsplit("/", 1)[-1].lower()
        if ".env" in nombre:
            raise PermissionError("Validación local: acceso a archivos .env bloqueado")
    if event in ("subprocess.Popen", "os.system", "os.posix_spawn", "socket.getaddrinfo"):
        raise PermissionError("Validación local: procesos externos y DNS bloqueados")
    if event in ("socket.connect", "socket.bind", "socket.sendto"):
        direccion = args[-1] if event == "socket.sendto" else args[1]
        if not isinstance(direccion, tuple) or direccion[0] not in ("127.0.0.1", "::1"):
            raise PermissionError("Validación local: red externa bloqueada")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", help="Guardar resumen JSON dentro del repositorio")
    parser.add_argument("--patron", default="test_*.py")
    args = parser.parse_args()
    os.chdir(ROOT)
    sys.dont_write_bytecode = True
    sys.addaudithook(proteger)
    start = time.perf_counter()
    files = list(ROOT.glob("*.py"))
    for directory in ("core", "simulator", "evaluation", "sensor", "dashboard", "scripts", "tests"):
        files.extend((ROOT / directory).rglob("*.py"))
    syntax_errors = []
    for file in files:
        try:
            ast.parse(file.read_text(encoding="utf-8-sig"), filename=str(file.relative_to(ROOT)))
        except SyntaxError as error:
            syntax_errors.append({"archivo": str(file.relative_to(ROOT)), "linea": error.lineno})
    modules = ["main", "configuracion", "analizador_ia", "scripts.configurar_alcance"]
    for directory in ("core", "simulator", "evaluation", "sensor"):
        modules.append(directory)
        modules.extend(f"{directory}.{p.stem}" for p in (ROOT / directory).glob("*.py") if p.stem not in ("__init__", "run_sensor"))
    ui = all(importlib.util.find_spec(n) for n in ("streamlit", "pandas", "plotly"))
    if ui:
        modules.extend(["dashboard.ui", "dashboard.workspace", "dashboard.pruebas_locales"])
    imports_ok, imports_error = [], []
    for name in sorted(set(modules)):
        try:
            importlib.import_module(name)
            imports_ok.append(name)
        except Exception as error:
            imports_error.append({"modulo": name, "tipo_error": type(error).__name__})
    result = unittest.TextTestRunner(verbosity=1).run(
        unittest.defaultTestLoader.discover("tests", pattern=args.patron, top_level_dir=".")
    )
    versiones = {}
    for name in ("streamlit", "pandas", "plotly", "google-genai", "python-dotenv"):
        try:
            versiones[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versiones[name] = None
    digest = hashlib.sha256()
    for file in sorted(files):
        digest.update(file.relative_to(ROOT).as_posix().encode() + b"\0" + file.read_bytes())
    reporte = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "plataforma": platform.system(),
               "python": platform.python_version(), "dependencias": versiones,
               "archivos_python": len(files), "errores_sintaxis": syntax_errors,
               "importaciones_verificadas": imports_ok, "errores_importacion": imports_error,
               "pruebas": {"ejecutadas": result.testsRun, "omitidas": len(result.skipped),
                            "fallos": len(result.failures), "errores": len(result.errors),
                            "casos_omitidos": [{"caso": t.id(), "motivo": reason} for t, reason in result.skipped]},
               "duracion_validacion_s": round(time.perf_counter() - start, 3),
               "sha256_fuentes_python": digest.hexdigest(),
               "controles": {"env_bloqueado": True, "dns_bloqueado": True, "red_externa_bloqueada": True,
                             "subprocesos_bloqueados": True, "loopback_interno_permitido": True}}
    if args.salida:
        output = (ROOT / args.salida).resolve()
        if not output.is_relative_to(ROOT):
            raise ValueError("El informe debe guardarse dentro del repositorio.")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in reporte.items() if k != "importaciones_verificadas"}, ensure_ascii=True))
    return 0 if result.wasSuccessful() and not syntax_errors and not imports_error else 1


if __name__ == "__main__":
    raise SystemExit(main())
