"""Motor de simulaciones sinteticas offline."""

from datetime import datetime, timedelta, timezone


def generar_registros(caso, indice=1, inicio=None):
    escenario = caso["escenario"]

    if not 1 <= indice <= 250:
        raise ValueError("Indice fuera del rango permitido.")

    inicio = inicio or datetime.now(timezone.utc)

    origen = f"192.0.2.{indice}"
    destino = "198.51.100.10"

    suricata = []
    zeek = []

    def conexion(puerto, segundo=0, protocolo="tcp"):
        momento = inicio + timedelta(seconds=segundo)

        zeek.append({
            "ts": momento.timestamp(),
            "uid": f"SIM-{indice}-{len(zeek)}",
            "id.orig_h": origen,
            "id.orig_p": 50000 + len(zeek),
            "id.resp_h": destino,
            "id.resp_p": puerto,
            "proto": protocolo,
            "duration": 0.2,
            "orig_bytes": 100,
            "resp_bytes": 200,
            "conn_state": "SF"
        })

    def alerta(segundo=0):
        momento = inicio + timedelta(seconds=segundo)

        suricata.append({
            "timestamp": momento.isoformat(),
            "event_type": "alert",
            "src_ip": origen,
            "src_port": 51000,
            "dest_ip": destino,
            "dest_port": 8080,
            "proto": "TCP",
            "alert": {
                "signature_id": 1000099,
                "signature": "SIMULACION - Evento HTTP controlado",
                "category": "Prueba controlada sintetica",
                "severity": 2
            }
        })

    if escenario == "SIM-01":
        conexion(443)
        esperado = False

    elif escenario == "SIM-02":
        conexion(8080)
        alerta()
        esperado = True

    elif escenario == "SIM-03":
        for i in range(12):
            conexion(10000 + i, i)
        esperado = True

    elif escenario == "SIM-04":
        conexion(23)
        esperado = True

    elif escenario == "SIM-05":
        for i in range(8):
            conexion(11000 + i, i)
        esperado = True

    elif escenario == "SIM-06":
        conexion(443)
        conexion(8080, 1)
        alerta(2)
        esperado = True

    elif escenario == "SIM-07":
        conexion(443)
        esperado = False

    elif escenario in ("SIM-08", "SIM-12"):
        conexion(1883 if escenario == "SIM-08" else 21)
        esperado = True

    elif escenario in ("SIM-09", "SIM-10"):
        conexion(443 if escenario == "SIM-09" else 9000)
        zeek.append({"ts": (inicio + timedelta(seconds=1)).timestamp(), "uid": f"AVISO-{indice}",
                     "id.orig_h": origen, "id.orig_p": 51000, "id.resp_h": destino,
                     "id.resp_p": 443 if escenario == "SIM-09" else 9000, "proto": "tcp",
                     "note": "SIMULACION::Autenticacion_repetida" if escenario == "SIM-09" else "SIMULACION::Comunicacion_inesperada"})
        esperado = True

    elif escenario == "SIM-11":
        conexion(53, protocolo="udp")
        esperado = False

    else:
        raise ValueError("Escenario no reconocido.")

    for registro in suricata + zeek:
        registro.update(synthetic=True, simulation_case_id=caso["case_id"], simulation_scenario=escenario)

    return {
        "case_id": caso["case_id"],
        "escenario": escenario,
        "nombre": caso["nombre"],
        "esperado": esperado,
        "origen": origen,
        "destino": destino,
        "suricata": suricata,
        "zeek": zeek
    }
