"""Servicio Linux AF_UNIX; no HTTP, sudo, comandos libres ni rutas recibidas del cliente."""
import json
import logging
import os
from pathlib import Path
import signal
import socket
import socketserver
import stat
import struct
import subprocess
import threading
import time

from .controller import CaptureController, ACTIVOS
from .policy import validar_politica, identificador

SOCKET = Path("/run/iot-security-sensor/control.sock")
BASE = Path("/var/lib/iot-security-sensor/captures")
POLICY = Path("/etc/iot-security-sensor/policy.json")
MAX_REQUEST = 8192


def interfaces_locales():
    """Solo consulta direcciones locales; no hace conexiones ni descubrimiento de red."""
    r = subprocess.run(["/usr/sbin/ip", "-j", "-4", "address", "show"], stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=3, check=True, env={"LC_ALL": "C", "PATH": "/usr/sbin:/usr/bin"})
    if len(r.stdout) > 1048576:
        raise ValueError("Inventario local de interfaces demasiado grande.")
    return [{"name": i["ifname"], "up": "UP" in i.get("flags", []), "promiscuous": "PROMISC" in i.get("flags", []),
             "addresses": [a["local"] for a in i.get("addr_info", []) if a.get("family") == "inet"]}
            for i in json.loads(r.stdout)]


class CaptureAPI:
    def __init__(self, controller):
        self.controller = controller

    def handle(self, uid, message):
        c = self.controller
        if uid != c.policy["operator_uid"]:
            raise PermissionError("Usuario no autorizado para este sensor.")
        if not isinstance(message, dict) or set(message) != {"op", "params"} or not isinstance(message["params"], dict):
            raise ValueError("Solicitud inválida.")
        op, params = message["op"], message["params"]
        if op in ("info", "status"):
            if params:
                raise ValueError("La consulta no admite parámetros.")
            if op == "status":
                return c.status()
            disponibles = c.interfaces()
            interfaces = []
            for i in disponibles:
                autorizada = c.policy["interfaces"].get(i["name"])
                if autorizada:
                    interfaces.append({**i, "addresses": [ip for ip in i["addresses"] if ip in autorizada["addresses"]],
                                       "networks": autorizada["networks"]})
            return {"interfaces": interfaces, "max_duration": c.policy["max_duration"], "status": c.status()}
        if op == "start":
            return c.start(params)
        if op == "stop":
            if set(params) != {"session_id", "capture_id"}:
                raise ValueError("Identifica la sesión y captura que deseas detener.")
            return c.stop(identificador(params["session_id"]), identificador(params["capture_id"]))
        raise ValueError("Operación no permitida.")


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            _, uid, _ = struct.unpack("3i", self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            line = self.rfile.readline(MAX_REQUEST + 1)
            if len(line) > MAX_REQUEST or not line.endswith(b"\n"):
                raise ValueError("Solicitud demasiado grande o incompleta.")
            response = {"ok": True, "data": self.server.api.handle(uid, json.loads(line))}
        except (ValueError, KeyError, TypeError, PermissionError) as error:
            response = {"ok": False, "error": str(error)}
        except (OSError, subprocess.SubprocessError):
            logging.exception("Fallo local del controlador")
            response = {"ok": False, "error": "Fallo del servicio local; consulta su journal."}
        self.wfile.write(json.dumps(response, allow_nan=False).encode() + b"\n")


def main():
    import fcntl
    if os.getuid() == 0:
        raise SystemExit("Ejecuta con el usuario de servicio, nunca como root.")
    os.umask(0o027)
    meta = POLICY.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022:
        raise SystemExit("La política debe ser un archivo root sin escritura de grupo/otros.")
    config = Path("/etc/iot-security-sensor/suricata.yaml").lstat()
    if not stat.S_ISREG(config.st_mode) or config.st_uid != 0 or config.st_mode & 0o022:
        raise SystemExit("La configuración Suricata debe pertenecer a root y no ser escribible por el operador.")
    policy = validar_politica(json.loads(POLICY.read_text(encoding="utf-8")))
    # Bloqueo de instancia: no borrar un socket que pueda pertenecer a otro servicio.
    instance = os.open(SOCKET.parent / "daemon.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o640)
    fcntl.flock(instance, fcntl.LOCK_EX | fcntl.LOCK_NB)
    capture_lock = os.open(SOCKET.parent / "capture.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o640)
    def acquire():
        try:
            fcntl.flock(capture_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Otro proceso tiene reservada la captura.") from error
    c = CaptureController(policy, BASE, interfaces_locales, acquire=acquire,
                          release=lambda: fcntl.flock(capture_lock, fcntl.LOCK_UN))
    if SOCKET.exists():
        if not stat.S_ISSOCK(SOCKET.lstat().st_mode):
            raise SystemExit("La ruta del socket está ocupada por un archivo inesperado.")
        SOCKET.unlink()  # Solo tras adquirir el bloqueo exclusivo de instancia.
    server = socketserver.UnixStreamServer(str(SOCKET), Handler)
    server.timeout = .25
    server.api = CaptureAPI(c)
    SOCKET.chmod(0o660)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    def supervise():
        while not stop.wait(.25):
            try:
                c.tick()
            except Exception:
                logging.exception("Fallo del supervisor; detener sensores")
                with c.lock:
                    if c.current and c.current["state"] in ACTIVOS:
                        c.current["error"] = "Error de supervisión; captura detenida."
                        if not c.reason:
                            c._begin_stop("error")  # No reiniciar el plazo de escalado en cada fallo.
    worker = threading.Thread(target=supervise, daemon=True)
    worker.start()
    try:
        while not stop.is_set():
            server.handle_request()
    finally:
        stop.set()
        worker.join(timeout=3)
        if c.current and c.current["state"] in ACTIVOS:
            c.stop(c.current["session_id"], c.current["capture_id"])
            deadline = time.monotonic() + 12
            while c.current["state"] in ACTIVOS and time.monotonic() < deadline:
                c.tick()
                time.sleep(.1)
        server.server_close()
        SOCKET.unlink(missing_ok=True)
        os.close(capture_lock)
        os.close(instance)


if __name__ == "__main__":
    main()
