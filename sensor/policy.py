"""Contrato cerrado entre la web sin privilegios y el servicio de captura."""
import ipaddress
import re
import uuid


def identificador(valor):
    if not isinstance(valor, str) or str(uuid.UUID(valor)) != valor:
        raise ValueError("Identificador UUID inválido.")
    return valor


def validar_politica(p):
    campos = {"operator_uid", "interfaces", "max_duration", "max_capture_bytes"}
    if not isinstance(p, dict) or set(p) != campos:
        raise ValueError("Política de sensor inválida.")
    if type(p["operator_uid"]) is not int or p["operator_uid"] <= 0:
        raise ValueError("El operador debe ser un usuario sin privilegios.")
    if type(p["max_duration"]) is not int or not 1 <= p["max_duration"] <= 600:
        raise ValueError("Duración máxima permitida: 1–600 segundos.")
    if type(p["max_capture_bytes"]) is not int or not 1048576 <= p["max_capture_bytes"] <= 1073741824:
        raise ValueError("Presupuesto por captura: 1 MiB–1 GiB.")
    if not isinstance(p["interfaces"], dict) or not 1 <= len(p["interfaces"]) <= 16:
        raise ValueError("Configura las interfaces autorizadas.")
    for nombre, limites in p["interfaces"].items():
        if nombre in ("any", "lo") or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}", nombre):
            raise ValueError("Interfaz no permitida.")
        if not isinstance(limites, dict) or set(limites) != {"addresses", "networks"}:
            raise ValueError("La interfaz requiere direcciones y redes autorizadas.")
        for campo in ("addresses", "networks"):
            if not isinstance(limites[campo], list) or not 1 <= len(limites[campo]) <= 32:
                raise ValueError("Lista de autorizaciones inválida.")
        redes = [ipaddress.IPv4Network(r, strict=True) for r in limites["networks"]]
        if any(r.prefixlen == 0 or r.is_multicast or r.is_loopback or r.is_unspecified for r in redes):
            raise ValueError("Red no permitida.")
        for valor in limites["addresses"]:
            ip = ipaddress.IPv4Address(valor)
            if ip.is_multicast or ip.is_loopback or ip.is_unspecified or not any(ip in r for r in redes):
                raise ValueError("IP del sensor fuera de las redes autorizadas.")
    return p


def validar_inicio(p, solicitud, interfaces):
    campos = {"session_id", "request_id", "interface", "source_ip", "scope", "duration", "confirmed", "promiscuous"}
    if not isinstance(solicitud, dict) or set(solicitud) != campos:
        raise ValueError("Solo se admiten parámetros estructurados de captura.")
    identificador(solicitud["session_id"])
    identificador(solicitud["request_id"])
    if solicitud["confirmed"] is not True or solicitud["promiscuous"] is not False:
        raise ValueError("Captura pasiva no promiscua y autorización expresa obligatorias.")
    duracion = solicitud["duration"]
    if type(duracion) is not int or not 1 <= duracion <= p["max_duration"]:
        raise ValueError("Duración fuera del límite autorizado.")
    nombre = solicitud["interface"]
    if not isinstance(nombre, str) or nombre not in p["interfaces"]:
        raise ValueError("Interfaz no autorizada.")
    actual = next((i for i in interfaces if i["name"] == nombre and i["up"]), None)
    ip = str(ipaddress.IPv4Address(solicitud["source_ip"]))
    if actual is None or ip not in actual["addresses"] or ip not in p["interfaces"][nombre]["addresses"]:
        raise ValueError("La IP autorizada no está actualmente en la interfaz disponible.")
    if actual.get("promiscuous", False):
        raise ValueError("La interfaz ya está en modo promiscuo; el administrador debe revisarla antes de continuar.")
    red = ipaddress.IPv4Network(solicitud["scope"], strict=True)
    if not any(red.subnet_of(ipaddress.IPv4Network(r)) for r in p["interfaces"][nombre]["networks"]):
        raise ValueError("Alcance fuera de la política del administrador.")
    return {**solicitud, "source_ip": ip, "scope": str(red), "bpf": f"ip and net {red}"}
