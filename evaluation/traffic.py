"""Transformaciones de metadatos; no abren sockets ni inician capturas."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def filtrar_registros(rows, ip="", protocolo="Todos"):
    ip = ip.strip().lower()
    return [r for r in rows if (not ip or any(ip in str(r.get(k, "")).lower() for k in ("origen", "destino")))
            and (protocolo == "Todos" or str(r.get("protocolo", "")).upper() == protocolo.upper())]


def comunicaciones(rows):
    counts = Counter((r.get("origen"), r.get("destino"), r.get("protocolo")) for r in rows)
    return [{"Origen": src, "Destino": dst, "Protocolo": proto, "Registros": count}
            for (src, dst, proto), count in counts.most_common(50)]


def fechas_locales(rows, zona):
    result = []
    for row in rows:
        timestamp = None
        try:
            dt = datetime.fromisoformat(str(row.get("hora", "")))
            if dt.tzinfo is None:
                try:
                    tz = ZoneInfo(zona)
                except ZoneInfoNotFoundError:
                    if zona == "UTC":
                        tz = timezone.utc
                    elif zona == "America/Santo_Domingo":
                        tz = timezone(timedelta(hours=-4))
                    else:
                        raise ValueError("Zona horaria no disponible.") from None
                dt = dt.replace(tzinfo=tz)
            timestamp = dt.isoformat()
        except (ValueError, TypeError):
            pass
        result.append({**row, "timestamp": timestamp})
    return result


def eventos_a_monitor(events):
    trafico, alertas = [], []
    for e in events:
        trafico.append({"timestamp": e["timestamp"], "hora": e["timestamp"], "origen": e["src_ip"],
                        "destino": e["dst_ip"], "puerto_origen": e["src_port"], "puerto_destino": e["dst_port"],
                        "protocolo": e["protocol"] or "Otro"})
        if e["type"] in ("alert", "notice"):
            alertas.append({"fecha": e["timestamp"], "origen": e["src_ip"], "destino": e["dst_ip"],
                            "puerto": e["dst_port"], "protocolo": e["protocol"], "firma": e["signature"],
                            "sid": e["details"].get("signature_id"), "categoria": e["category"],
                            "severidad": {"alta": 1, "media": 2, "baja": 3}.get(e["severity"], 3)})
    return trafico, alertas
