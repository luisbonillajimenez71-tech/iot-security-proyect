import hashlib
import os
import re
from pathlib import Path

BASE = Path(
    os.environ.get("LAB_DIR", str(Path.home() / "iot-security-lab"))
).expanduser().resolve()

EXPORT = BASE / "export"

ARCHIVOS_PERMITIDOS = (
    "eve.json",
    "zeek_conn.json",
    "zeek_http.json",
    "zeek_dns.json",
    "zeek_notice.json",
    "zeek_ssl.json",
)


def listar_pruebas():
    """Lista exportaciones con registros y manifiesto de integridad."""

    if not EXPORT.is_dir():
        return []

    return sorted(
        [
            carpeta.name
            for carpeta in EXPORT.iterdir()
            if carpeta.is_dir()
            and not carpeta.is_symlink()
            and (carpeta / "eve.json").is_file()
            and (carpeta / "SHA256SUMS.txt").is_file()
        ],
        reverse=True,
    )


def verificar_prueba(nombre, *, con_datos=False):
    """Verifica los hashes y devuelve las rutas autorizadas."""

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", nombre):
        raise ValueError("Identificador de prueba invalido.")

    carpeta = EXPORT / nombre

    if carpeta.is_symlink() or not carpeta.is_dir():
        raise ValueError("Carpeta de prueba invalida.")

    manifiesto = carpeta / "SHA256SUMS.txt"

    if manifiesto.is_symlink():
        raise ValueError("Manifiesto invalido.")

    hashes = {}

    for linea in manifiesto.read_text().splitlines():
        partes = linea.split(maxsplit=1)

        if len(partes) != 2:
            raise ValueError("Manifiesto de integridad invalido.")

        esperado, archivo = partes
        archivo = archivo.removeprefix("*").removeprefix("./")

        if archivo not in ARCHIVOS_PERMITIDOS:
            raise ValueError("Archivo no permitido en el manifiesto.")

        if archivo in hashes:
            raise ValueError("Archivo duplicado en el manifiesto.")

        if not re.fullmatch(r"[a-fA-F0-9]{64}", esperado):
            raise ValueError("Hash SHA-256 invalido.")

        hashes[archivo] = esperado.lower()

    if "eve.json" not in hashes:
        raise ValueError("Falta el registro principal de Suricata.")

    rutas = []
    datos = {}

    for archivo in ARCHIVOS_PERMITIDOS:
        ruta = carpeta / archivo

        if archivo not in hashes:
            if ruta.exists():
                raise ValueError(f"Archivo sin hash: {archivo}")
            continue

        if not ruta.is_file() or ruta.is_symlink():
            raise ValueError(f"Archivo no encontrado o invalido: {archivo}")

        with ruta.open("rb") as contenido:
            if con_datos:
                data = contenido.read(32 * 1024 * 1024 + 1)
                if len(data) > 32 * 1024 * 1024:
                    raise ValueError("El archivo supera 32 MiB; prepara un segmento de evidencia.")
                actual = hashlib.sha256(data).hexdigest()
            else:
                actual = hashlib.file_digest(contenido, "sha256").hexdigest()

        if actual != hashes[archivo]:
            raise ValueError(f"Integridad incorrecta: {archivo}")

        rutas.append(ruta)
        if con_datos:
            datos[archivo] = data

    return datos if con_datos else rutas
