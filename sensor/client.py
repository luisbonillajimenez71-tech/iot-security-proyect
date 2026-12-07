"""Cliente local sin privilegios. Solo IPC Unix con plazo y respuesta acotados."""
import json
import os
from pathlib import Path
import platform
import socket
import stat

from .policy import identificador

SOCKET = Path("/run/iot-security-sensor/control.sock")
BASE = Path("/var/lib/iot-security-sensor/captures")


class SensorUnavailable(RuntimeError):
    pass


def request(op, params=None):
    if platform.system() != "Linux" or not hasattr(socket, "AF_UNIX"):
        raise SensorUnavailable("Control de captura disponible solo en Kali/Linux preparado. Windows conserva análisis y simulación.")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise SensorUnavailable("No ejecutes Streamlit como root.")
    try:
        info = SOCKET.lstat()
        if not stat.S_ISSOCK(info.st_mode) or info.st_mode & 0o007 or info.st_uid == os.getuid():
            raise SensorUnavailable("Socket de sensor inseguro: requiere un usuario de servicio separado y sin permisos para otros.")
        parent = SOCKET.parent.lstat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_mode & 0o022 or parent.st_uid not in (0, info.st_uid):
            raise SensorUnavailable("Directorio del socket inseguro; requiere administración y permisos restringidos.")
        data = json.dumps({"op": op, "params": params or {}}, allow_nan=False).encode() + b"\n"
        if len(data) > 8192:
            raise ValueError("Solicitud demasiado grande.")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(3)
            conn.connect(str(SOCKET))
            # Verificar la identidad real del servidor; no confiar solo en el archivo socket.
            import struct
            _, uid, _ = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid != info.st_uid:
                raise SensorUnavailable("Identidad del servicio local incorrecta.")
            conn.sendall(data)
            with conn.makefile("rb") as stream:
                line = stream.readline(65537)
        if len(line) > 65536 or not line.endswith(b"\n"):
            raise SensorUnavailable("Respuesta del sensor incompleta o demasiado grande.")
        response = json.loads(line)
        if not isinstance(response, dict) or type(response.get("ok")) is not bool:
            raise SensorUnavailable("Respuesta del sensor inválida.")
        if not response["ok"]:
            raise ValueError(response.get("error", "Operación rechazada por el sensor."))
        return response["data"]
    except (OSError, json.JSONDecodeError) as error:
        raise SensorUnavailable("Sensor local no disponible. Revisa el servicio y los permisos; no se ha verificado una captura activa.") from error


def archivo_captura(capture_id, nombre):
    identificador(capture_id)
    if nombre not in ("trafico.log", "suricata/eve.json", "status.json", "manifest.json"):
        raise ValueError("Archivo de captura no permitido.")
    p = BASE / capture_id / nombre
    for ancestor in (BASE, BASE / capture_id, p.parent, p):
        if ancestor.is_symlink():
            raise ValueError("No se admiten enlaces en las capturas controladas.")
    return p


def importar_finalizada(store, sid, status):
    """Incorpora una copia verificada sin mover ni modificar el directorio del sensor."""
    import hashlib
    from evaluation import service
    from evaluation.store import MAX_ARTIFACT, json_bytes
    s = store.get(sid)
    if (s["modalidad"] != "campo" or status.get("session_id") != sid
            or status.get("state") not in ("detenido", "finalizado", "error") or not status.get("ended_utc")):
        raise ValueError("Solo se importan capturas terminadas de esta sesión de campo.")
    cid = identificador(status["capture_id"])
    if not any(c["capture_id"] == cid for c in s.get("capturas", [])):
        raise ValueError("La sesión no conserva la autorización de esta captura.")
    manifest_path = archivo_captura(cid, "manifest.json")
    if manifest_path.stat().st_size > 65536:
        raise ValueError("Manifiesto demasiado grande.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    path = archivo_captura(cid, "suricata/eve.json")
    with path.open("rb") as f:
        data = f.read(MAX_ARTIFACT + 1)
    if len(data) > MAX_ARTIFACT:
        raise ValueError("EVE supera los 32 MiB del almacén. Conserva la captura original y prepara un segmento verificable; no se truncó.")
    if hashlib.sha256(data).hexdigest() != manifest.get("suricata/eve.json"):
        raise ValueError("La evidencia no coincide con el manifiesto final del sensor.")
    resultado = service.vincular_logs(store, sid, {"eve.json": data}, "real")
    if not any(a["nombre"] == f"captura_{cid}.json" for a in resultado["artifacts"]):
        store.add(sid, f"captura_{cid}.json", "captura_controlada", json_bytes({"status": status, "manifest": manifest}))
    return store.get(sid)


def _asociar(doc, params, status):
    identificador(status["capture_id"])
    if status.get("session_id") != doc["id"] or status.get("request_id") != params["request_id"]:
        raise ValueError("La respuesta no corresponde a la autorización de esta sesión.")
    doc["captura_controlada"] = status["capture_id"]
    if not any(c["capture_id"] == status["capture_id"] for c in doc.get("capturas", [])):
        doc.setdefault("capturas", []).append({**params, "capture_id": status["capture_id"], "started_utc": status["started_utc"]})
    doc["live"], doc["procedencia"] = True, "real"
    doc.pop("captura_inicio_pendiente", None)


def iniciar_sesion(store, sid, params):
    """Reserva transaccional: una evaluación no puede cambiar la fuente a mitad de inicio."""
    import ipaddress
    from evaluation.service import editable
    resultado = {}
    def update(doc):
        editable(doc)
        if (doc["modalidad"] != "campo" or params.get("session_id") != sid
                or params.get("source_ip") != doc["alcance"]["sensor"]
                or not ipaddress.IPv4Network(params["scope"]).subnet_of(ipaddress.IPv4Network(doc["alcance"]["subred"]))):
            raise ValueError("La captura no corresponde al alcance y origen de esta sesión de campo.")
        try:
            estado = request("start", params)
        except SensorUnavailable:
            # La respuesta puede perderse después de iniciar: no asumir que no hay procesos.
            doc["captura_inicio_pendiente"] = params
            return
        _asociar(doc, params, estado)
        resultado.update(estado)
    store.mutate(sid, update)
    return resultado or None


def resolver_inicio(store, sid):
    """Consulta ordenada al mismo servicio; nunca reenvía automáticamente un inicio."""
    estado = request("status")
    def update(doc):
        pendiente = doc.get("captura_inicio_pendiente")
        if not pendiente:
            return
        if estado.get("request_id") == pendiente["request_id"]:
            _asociar(doc, pendiente, estado)
        elif estado["state"] not in ("iniciando", "activo", "deteniendo"):
            doc.pop("captura_inicio_pendiente", None)
        else:
            raise ValueError("El sensor tiene otra captura. No se libera la solicitud hasta verificar su finalización.")
    return store.mutate(sid, update)
