"""Supervisor de dos procesos conocidos; ningún parámetro se interpreta como shell."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import threading
import time
import uuid

from .policy import validar_inicio, validar_politica

ACTIVOS = {"iniciando", "activo", "deteniendo"}


def utc():
    return datetime.now(timezone.utc).isoformat()


def cola(path, limite=65536):
    try:
        with Path(path).open("rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - limite))
            return f.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def contadores(directorio):
    """N/D si el programa no informó el contador; nunca inferir cero."""
    import re
    p = Path(directorio)
    texto = cola(p / "tcpdump.stderr")
    resultado = {"capturados_tcpdump": None, "descartados_kernel_tcpdump": None, "decodificados_suricata": None}
    for key, etiqueta in (("capturados_tcpdump", "captured"), ("descartados_kernel_tcpdump", "dropped by kernel")):
        valores = re.findall(r"(?m)^(\d+) packets? " + etiqueta + r"\s*$", texto)
        if valores:
            resultado[key] = int(valores[-1])
    for linea in reversed(cola(p / "suricata" / "eve.json", 2097152).splitlines()):
        try:
            registro = json.loads(linea)
            if isinstance(registro, dict) and registro.get("event_type") == "stats":
                valor = registro.get("stats", {}).get("decoder", {}).get("pkts")
                if type(valor) is int and valor >= 0:
                    resultado["decodificados_suricata"] = valor
                    break
        except (ValueError, AttributeError, TypeError):
            continue
    return resultado


def salida_esperada(codigo, motivo):
    # No hay wrapper timeout en el controlador. 124 solo es tolerable tras vencer SU plazo.
    return codigo in (0, -signal.SIGINT, 130) or (codigo == 124 and motivo == "duracion")


class CaptureController:
    def __init__(self, policy, base, interfaces, *, popen=subprocess.Popen, clock=time.monotonic,
                 send_signal=None, acquire=None, release=None):
        self.policy = validar_politica(policy)
        self.base = Path(base)
        self.base.mkdir(parents=True, exist_ok=True)
        self.interfaces = interfaces
        self.popen, self.clock = popen, clock
        self.send_signal = send_signal or (lambda p, sig: os.killpg(p.pid, sig))
        self.acquire = acquire or (lambda: None)
        self.release = release or (lambda: None)
        self.lock = threading.RLock()
        self.processes, self.handles = {}, []
        self.current = None
        self.reason, self.phase = None, None
        self.started = self.phase_time = self.last_stats = 0

    def start(self, request):
        with self.lock:
            params = validar_inicio(self.policy, request, self.interfaces())
            if self.current and self.current["request_id"] == params["request_id"]:
                if any(self.current.get(k) != v for k, v in params.items()):
                    raise ValueError("El identificador de petición ya tiene otros parámetros.")
                return self.status()
            if self.current and self.current["state"] in ACTIVOS:
                raise ValueError("Ya hay una captura; espera su finalización.")
            self.acquire()
            self.processes, self.handles = {}, []
            self.reason, self.phase = None, None
            cid = str(uuid.uuid4())
            p = self.base / cid
            self.started = self.clock()
            self.last_stats = self.started
            self.current = {**params, "capture_id": cid, "state": "iniciando", "started_utc": utc(), "ended_utc": None,
                            "error": None, "ready": {"tcpdump": False, "suricata": False}}
            try:
                p.mkdir(mode=0o750)
                (p / "suricata").mkdir(mode=0o750)
                # Generado íntegramente por el servicio; solo el nombre validado es variable.
                (p / "pcap.yaml").write_text("%YAML 1.1\n---\npcap:\n  - interface: " + params["interface"] +
                    "\n    promisc: no\n  - interface: default\n    promisc: no\n", encoding="utf-8")
                commands = {
                    "tcpdump": ["/usr/bin/tcpdump", "-p", "-i", params["interface"], "-nn", "-tttt", "-q", "-l", params["bpf"]],
                    "suricata": ["/usr/bin/suricata", "--pcap=" + params["interface"], "-c", "/etc/iot-security-sensor/suricata.yaml",
                                 "--include", str(p / "pcap.yaml"), "-l", str(p / "suricata"),
                                 "--set", "unix-command.enabled=no", params["bpf"]],
                }
                for name, cmd in commands.items():
                    salida = p / ("trafico.log" if name == "tcpdump" else "suricata-console.log")
                    stdout = salida.open("xb")
                    self.handles.append(stdout)
                    stderr = (p / (name + ".stderr")).open("xb")
                    self.handles.append(stderr)
                    self.processes[name] = self.popen(cmd, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                        shell=False, start_new_session=True, close_fds=True,
                        env={"PATH": "/usr/bin:/usr/sbin", "LC_ALL": "C", "TZ": "UTC"})
                self._save()
            except (OSError, ValueError):
                self.current["error"] = "No se pudieron iniciar ambos sensores; revisa el journal y la preparación del servicio."
                self._begin_stop("error")
                if not self.processes:
                    self._finish()
            return self.status()

    def stop(self, session_id, capture_id):
        with self.lock:
            if not self.current or (session_id, capture_id) != (self.current["session_id"], self.current["capture_id"]):
                raise ValueError("La captura no pertenece a esta sesión.")
            if self.current["state"] in ACTIVOS and not self.reason:
                self._begin_stop("operador")
            return self.status()

    def _signal(self, sig):
        for process in self.processes.values():
            if process.poll() is None:
                try:
                    self.send_signal(process, sig)
                except ProcessLookupError:
                    pass

    def _begin_stop(self, reason):
        self.reason, self.phase = reason, "INT"
        self.phase_time = self.clock()
        self.current["state"] = "deteniendo"
        self._signal(signal.SIGINT)

    def tick(self):
        with self.lock:
            if not self.current or self.current["state"] not in ACTIVOS:
                return
            now = self.clock()
            p = self.base / self.current["capture_id"]
            alive = {n: proc.poll() is None for n, proc in self.processes.items()}
            if self.reason:
                if not any(alive.values()):
                    self._finish()
                elif now - self.phase_time >= (5 if self.phase == "INT" else 2):
                    self.phase_time = now
                    if self.phase == "INT":
                        self.phase = "TERM"
                        self._signal(signal.SIGTERM)
                    else:
                        self.phase = "KILL"
                        self.current["error"] = "Se requirió terminación forzada de un sensor."
                        self._signal(getattr(signal, "SIGKILL", 9))
                return
            if len(alive) != 2 or not all(alive.values()):
                self.current["error"] = "Un sensor terminó antes del plazo autorizado."
                self._begin_stop("error")
                return
            if now - self.started >= self.current["duration"]:
                self._begin_stop("duracion")
                return
            if sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) > self.policy["max_capture_bytes"]:
                self.current["error"] = "Se alcanzó el presupuesto de registros; captura detenida para proteger el almacenamiento."
                self._begin_stop("error")
                return
            tcp = cola(p / "tcpdump.stderr")
            suri = cola(p / "suricata-console.log") + cola(p / "suricata.stderr") + cola(p / "suricata" / "suricata.log")
            # Confirmación ligada a estos Popen: no perderla cuando el mensaje salga de la cola del log.
            self.current["ready"] = {"tcpdump": self.current["ready"]["tcpdump"] or "listening on " in tcp,
                                     "suricata": self.current["ready"]["suricata"] or "engine started" in suri.lower()}
            if all(self.current["ready"].values()):
                self.current["state"] = "activo"
            elif now - self.started >= 20:
                self.current["error"] = "Inicio no confirmado por ambos sensores en 20 segundos."
                self._begin_stop("error")
            if now - self.last_stats >= 5 and hasattr(signal, "SIGUSR1"):
                self.last_stats = now
                proc = self.processes["tcpdump"]
                try:
                    self.send_signal(proc, signal.SIGUSR1)
                except ProcessLookupError:
                    pass

    def _finish(self):
        bad = any(not salida_esperada(p.poll(), self.reason) for p in self.processes.values())
        if bad and not self.current["error"]:
            self.current["error"] = "Un sensor devolvió un código de salida no esperado."
        self.current["state"] = "error" if self.current["error"] else "finalizado" if self.reason == "duracion" else "detenido"
        self.current["ended_utc"] = utc()
        self.current["elapsed_seconds"] = max(0, self.clock() - self.started)
        for handle in self.handles:
            handle.close()
        try:
            self._save()
            p = self.base / self.current["capture_id"]
            files = {}
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    h = hashlib.sha256()
                    with f.open("rb") as stream:
                        for chunk in iter(lambda: stream.read(1048576), b""):
                            h.update(chunk)
                    files[f.relative_to(p).as_posix()] = h.hexdigest()
            (p / "manifest.json").write_text(json.dumps(files, indent=2), encoding="utf-8")
        except (OSError, ValueError):
            self.current["state"] = "error"
            self.current["error"] = "La captura terminó, pero no se pudo guardar su estado o manifiesto de integridad. Conserva los registros y revisa almacenamiento/permisos."
            try:
                self._save()
            except (OSError, ValueError):
                pass  # El error queda visible en memoria; no declarar un sellado correcto.
        finally:
            self.release()

    def _save(self):
        p = self.base / self.current["capture_id"]
        if p.exists():
            (p / "status.json").write_text(json.dumps(self.status(), indent=2), encoding="utf-8")

    def status(self):
        with self.lock:
            if not self.current:
                return {"state": "detenido", "capture_id": None, "processes": {}, "updated_utc": utc()}
            d = dict(self.current)
            elapsed = d.get("elapsed_seconds", max(0, self.clock() - self.started))
            d.update(elapsed_seconds=round(elapsed, 1), remaining_seconds=max(0, round(d["duration"] - elapsed, 1)),
                     updated_utc=utc(), processes={n: {"pid": p.pid, "running": p.poll() is None,
                                                     "exit_code": p.poll(), "ready": d["ready"].get(n, False)}
                                                 for n, p in self.processes.items()})
            if d["state"] == "activo" and not all(p["running"] for p in d["processes"].values()):
                d["state"] = "deteniendo"
                d["error"] = "Un sensor dejó de ejecutarse; el supervisor debe finalizar la captura."
            p = self.base / d["capture_id"]
            d["counters"] = contadores(p)
            d["log_updates"] = {}
            for name, f in (("tcpdump", p / "trafico.log"), ("suricata", p / "suricata" / "eve.json")):
                try:
                    d["log_updates"][name] = datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat() if f.is_file() else None
                except OSError:
                    d["log_updates"][name] = None
            return d
