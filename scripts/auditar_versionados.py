"""Comprobación local heurística; informa ubicaciones, nunca valores sensibles.

No abre .env, credenciales declaradas, binarios ni el historial de commits.
Revisa contenido del índice y archivos de trabajo destinados a la entrega.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TEXTOS = {".py", ".md", ".toml", ".txt", ".sh", ".rules", ".json", ".yaml", ".yml", ".service", ".css", ".csv", ".html", ".js"}
PATRONES = {
    "google_api_key": r"AIza[0-9A-Za-z_-]{35}",
    "aws_access_key": r"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "github_token": r"(?:ghp_|github_pat_)[A-Za-z0-9_]{30,}",
    "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "credencial_en_url": r"https?://[^\s/@:]+:[^\s/@]+@",
    "referencia_red_institucional": r"\b172\.20\.\d{1,3}\.\d{1,3}\b",
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def main():
    tracked = set(git("ls-files", "-z").decode().split("\0")) - {""}
    nuevos = set(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")) - {""}
    findings, excluded, scanned = [], [], 0
    for nombre in sorted(tracked | nuevos):
        p = ROOT / nombre
        low = p.name.lower()
        if ".env" in low or low in {"secrets.toml", "credentials", "credentials.json"} or p.suffix.lower() in {".pem", ".key", ".p12"}:
            excluded.append({"archivo": nombre, "motivo": "archivo potencialmente secreto: no leído"})
            if nombre in tracked:
                findings.append({"archivo": nombre, "origen": "nombre versionado", "tipo": "revisar_archivo_potencialmente_secreto"})
            continue
        if p.is_symlink() or not p.is_file() or (p.suffix.lower() not in TEXTOS and p.name != ".gitignore") or p.stat().st_size > 1048576:
            excluded.append({"archivo": nombre, "motivo": "binario, enlace, extensión no revisada o tamaño >1 MiB"})
            continue
        versiones = [("trabajo", p.read_bytes())]
        if nombre in tracked:
            index = git("show", ":" + nombre)
            if index != versiones[0][1]:
                versiones.append(("indice", index))
        for origen, data in versiones:
            scanned += 1
            for numero, linea in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
                for tipo, patron in PATRONES.items():
                    if re.search(patron, linea):
                        findings.append({"archivo": nombre, "origen": origen, "linea": numero, "tipo": tipo})
    report = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "versiones_texto_revisadas": scanned,
              "archivos_versionados": len(tracked), "nuevos_no_ignorados": len(nuevos),
              "hallazgos": findings, "exclusiones": excluded,
              "alcance": "Índice Git y archivos de trabajo/no ignorados; no historial, .env ni contenidos binarios. Heurística: no prueba ausencia de toda información sensible."}
    out = ROOT / "docs/auditoria_versionados_final.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "exclusiones"}, ensure_ascii=True))


if __name__ == "__main__":
    main()
