"""Reproducción de evidencia sintética con el reloj del operador, en solo lectura."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import datetime

from .service import eventos_sesion

FACTOR_BASE = 24  # Un minuto del registro pasa en 2,5 segundos a velocidad 1×.
VELOCIDADES = (0.5, 1, 2, 4)


@dataclass(frozen=True)
class Pista:
    inicio: datetime | None
    tiempos: tuple
    eventos: tuple
    omitidos: int = 0

    @property
    def duracion(self):
        return self.tiempos[-1] if self.tiempos else 0.0

    def visibles(self, segundos):
        if segundos is None:
            return ()
        return self.eventos[:bisect_right(self.tiempos, segundos)]


def ordenar_eventos(eventos):
    fechas = []
    omitidos = 0
    for evento in eventos:
        try:
            fecha = datetime.fromisoformat(evento.get("timestamp") or "")
            if fecha.utcoffset() is None:
                raise ValueError("Fecha sin zona horaria")
        except (ValueError, TypeError, OverflowError):
            omitidos += 1
        else:
            fechas.append((fecha, evento))
    fechas.sort(key=lambda par: par[0])
    inicio = fechas[0][0] if fechas else None
    return Pista(inicio, tuple((fecha - inicio).total_seconds() for fecha, _ in fechas),
                 tuple(evento for _, evento in fechas), omitidos)


def fuentes_sinteticas(sesion):
    """Solo los archivos que registró el motor en una ejecución sintética terminada."""
    if not sesion.get("demostracion") or sesion["modalidad"] != "sintetica" or sesion["procedencia"] != "sintetica":
        raise ValueError("La reproducción requiere una sesión de demostración con procedencia sintética.")
    ejecucion = next((r for r in reversed(sesion["runs"]) if r["estado"] == "completada"), None)
    if not ejecucion or not ejecucion.get("fuentes_ids"):
        raise ValueError("Ejecuta un plan sintético en esta demostración para disponer de registros reproducibles.")
    ids = tuple(ejecucion["fuentes_ids"])
    permitidos = {a["id"] for a in sesion["artifacts"] if a["tipo"] == "log_sintetico"}
    if not set(ids) <= permitidos:
        raise ValueError("La ejecución contiene referencias ajenas a sus registros sintéticos.")
    return sesion["id"], ejecucion["id"], ids


def cargar_pista(store, sesion):
    _, _, ids = fuentes_sinteticas(sesion)
    eventos, avisos = eventos_sesion(store, {**sesion, "ids": ids})
    if avisos:
        raise ValueError("La ejecución contiene registros que no se pudieron leer íntegramente.")
    return ordenar_eventos(eventos)


@dataclass(frozen=True)
class Cursor:
    segundos: float | None = None
    inicio: float | None = None
    velocidad: float = 1

    def posicion(self, ahora):
        if self.inicio is None:
            return self.segundos
        return self.segundos + max(0, ahora - self.inicio) * FACTOR_BASE * self.velocidad

    def reproducir(self, ahora, duracion):
        posicion = self.posicion(ahora)
        return replace(self, inicio=ahora, segundos=0 if posicion is None or posicion >= duracion else posicion)

    def pausar(self, ahora):
        return replace(self, inicio=None, segundos=self.posicion(ahora))

    def reiniciar(self):
        return Cursor(velocidad=self.velocidad)

    def cambiar_velocidad(self, velocidad, ahora):
        if velocidad not in VELOCIDADES:
            raise ValueError("Velocidad de reproducción no disponible.")
        return Cursor(self.posicion(ahora), None if self.inicio is None else ahora, velocidad)
