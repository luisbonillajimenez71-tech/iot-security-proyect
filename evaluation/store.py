"""Sesiones persistentes y artefactos inmutables con integridad comprobable."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid
import zipfile

MAX_ARTIFACT = 32 * 1024 * 1024


def ahora():
    return datetime.now(timezone.utc).isoformat()


def lab_dir():
    return Path(os.environ.get("LAB_DIR", str(Path.home() / "iot-security-lab"))).expanduser().resolve()


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


class Store:
    def __init__(self, base=None):
        self.base = Path(base) if base is not None else lab_dir() / "evaluations"
        self.base.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = self.base / "sessions.sqlite3"
        if self.db.is_symlink():
            raise ValueError("La base de sesiones no puede ser un enlace.")
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS artifacts(
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL, name TEXT NOT NULL,
                    kind TEXT NOT NULL, created TEXT NOT NULL, sha256 TEXT NOT NULL, data BLOB NOT NULL);
            """)
        if os.name != "nt":
            self.db.chmod(0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.db, timeout=10)
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def create(self, entorno, modalidad, subred="", sensor=""):
        if not isinstance(entorno, str) or not 1 <= len(entorno.strip()) <= 120:
            raise ValueError("Indica un entorno de 1 a 120 caracteres.")
        if modalidad not in ("sintetica", "campo"):
            raise ValueError("Modalidad no permitida.")
        if modalidad == "campo":
            from simulator.campo import validar_destino
            import ipaddress
            red = ipaddress.IPv4Network(subred, strict=False)
            # Reutiliza la política RFC1918 incluso sin dispositivos seleccionados.
            validar_destino(str(next(red.hosts())), str(red))
            subred = str(red)
            if sensor:
                sensor = validar_destino(sensor, subred)
        else:
            subred, sensor = "", ""
        s = {"schema_version": 1, "id": str(uuid.uuid4()), "entorno": entorno.strip(),
             "modalidad": modalidad, "creada_utc": ahora(), "actualizada_utc": ahora(),
             "estado": "borrador", "revision": 0,
             "alcance": {"subred": subred, "sensor": sensor, "destinos": [],
                         "casos": [], "puerto_http": 80, "puerto_tls": 443},
             "inventario": [], "inventario_fuentes": [], "inventario_procedencia": "sin_verificar",
             "plan": None, "runs": [], "artifacts": [],
             "ids": [], "live": False, "procedencia": "sintetica" if modalidad == "sintetica" else "sin_verificar"}
        with self.connect() as db:
            db.execute("INSERT INTO sessions VALUES (?,?)", (s["id"], json.dumps(s)))
        return s

    @staticmethod
    def _get(db, sid):
        row = db.execute("SELECT body FROM sessions WHERE id=?", (sid,)).fetchone()
        if not row:
            raise ValueError("Sesión no encontrada.")
        return json.loads(row[0])

    def get(self, sid):
        with self.connect() as db:
            return self._get(db, sid)

    def list(self, entorno=None):
        with self.connect() as db:
            rows = [json.loads(r[0]) for r in db.execute("SELECT body FROM sessions ORDER BY rowid DESC")]
        return [r for r in rows if entorno is None or r["entorno"] == entorno]

    def mutate(self, sid, fn):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            s = self._get(db, sid)
            fn(s)
            s["revision"] += 1
            s["actualizada_utc"] = ahora()
            db.execute("UPDATE sessions SET body=? WHERE id=?", (json.dumps(s, allow_nan=False), sid))
        return s

    def add(self, sid, name, kind, data):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.(json|jsonl|csv|txt)", name):
            raise ValueError("Nombre de artefacto no permitido.")
        if not isinstance(data, bytes) or len(data) > MAX_ARTIFACT:
            raise ValueError("El artefacto supera el límite de 32 MiB.")
        aid = str(uuid.uuid4())
        meta = {"id": aid, "nombre": name, "tipo": kind, "creado_utc": ahora(),
                "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            s = self._get(db, sid)
            if sum(a["bytes"] for a in s["artifacts"]) + len(data) > 128 * 1024 * 1024:
                raise ValueError("La sesión supera 128 MiB; crea otra sesión.")
            db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?,?)",
                       (aid, sid, name, kind, meta["creado_utc"], meta["sha256"], data))
            s["artifacts"].append(meta)
            s["revision"] += 1
            s["actualizada_utc"] = ahora()
            db.execute("UPDATE sessions SET body=? WHERE id=?", (json.dumps(s), sid))
        return meta

    def read(self, sid, aid):
        with self.connect() as db:
            s = self._get(db, sid)
            meta = next((a for a in s["artifacts"] if a["id"] == aid), None)
            row = db.execute("SELECT sha256,data FROM artifacts WHERE id=? AND session_id=?", (aid, sid)).fetchone()
        if row is None or meta is None or row[0] != meta["sha256"] or hashlib.sha256(row[1]).hexdigest() != row[0]:
            raise ValueError("Artefacto ausente o con integridad incorrecta.")
        return row[1]

    def preview(self, sid, aid, max_bytes=2 * 1024 * 1024):
        """Cola acotada para visualización. Un fragmento no verifica el hash completo."""
        if type(max_bytes) is not int or not 1 <= max_bytes <= 2 * 1024 * 1024:
            raise ValueError("Límite de lectura inválido.")
        with self.connect() as db:
            s = self._get(db, sid)
            meta = next((a for a in s["artifacts"] if a["id"] == aid), None)
            row = db.execute("SELECT sha256,length(data),substr(data,max(1,length(data)-?+1),?) "
                             "FROM artifacts WHERE id=? AND session_id=?", (max_bytes, max_bytes, aid, sid)).fetchone()
        if row is None or meta is None or row[0] != meta["sha256"] or row[1] != meta["bytes"]:
            raise ValueError("Evidencia ausente o con metadatos incorrectos.")
        parcial = row[1] > max_bytes
        if not parcial and hashlib.sha256(row[2]).hexdigest() != row[0]:
            raise ValueError("Artefacto con integridad incorrecta.")
        return row[2], parcial

    def bundle(self, sid):
        """Snapshot transaccional de documento + artefactos, sin rutas externas."""
        with self.connect() as db:
            db.execute("BEGIN")
            s = self._get(db, sid)
            from .service import csv_metricas
            items = [("sesion.json", json_bytes(s)), ("metricas.csv", csv_metricas(s))]
            for a in s["artifacts"]:
                row = db.execute("SELECT data FROM artifacts WHERE id=? AND session_id=?", (a["id"], sid)).fetchone()
                if row is None or hashlib.sha256(row[0]).hexdigest() != a["sha256"]:
                    raise ValueError("No se puede exportar una evidencia alterada.")
                items.append((f"evidencias/{a['id']}-{a['nombre']}", row[0]))
        items.append(("SHA256SUMS.txt", "".join(
            f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in items).encode()))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in items:
                archive.writestr(name, data)
        return buffer.getvalue()

    def bundle_environment(self, entorno):
        if not isinstance(entorno, str) or not entorno.strip():
            raise ValueError("Selecciona un nombre de entorno explícito para exportar.")
        sesiones = self.list(entorno)
        if not sesiones or len(sesiones) > 20:
            raise ValueError("Selecciona un entorno con entre 1 y 20 sesiones para exportar.")
        items = [("entorno.json", json_bytes({"entorno": entorno, "exportado_utc": ahora(),
                                              "sesiones": [s["id"] for s in sesiones]}))]
        total = 0
        for s in sesiones:
            data = self.bundle(s["id"])
            total += len(data)
            if total > 256 * 1024 * 1024:
                raise ValueError("El paquete supera 256 MiB; exporta las sesiones individualmente.")
            items.append((f"sesiones/{s['id']}.zip", data))
        items.append(("SHA256SUMS.txt", "".join(
            f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in items).encode()))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in items:
                archive.writestr(name, data)
        return buffer.getvalue()
