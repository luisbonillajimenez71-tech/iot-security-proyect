"""Catalogo de escenarios de validacion IoT."""

ESCENARIOS = {
    "SIM-01": {
        "nombre": "Trafico legitimo",
        "descripcion": "Linea base de actividad normal.",
        "categoria": "Linea base",
        "esperado": False,
    },
    "SIM-02": {
        "nombre": "Evento HTTP controlado",
        "descripcion": "Validacion de firmas de prueba.",
        "categoria": "Prueba controlada",
        "esperado": True,
    },
    "SIM-03": {
        "nombre": "Escaneo sintetico",
        "descripcion": "Evaluacion offline de eventos de escaneo.",
        "categoria": "Posible escaneo de puertos",
        "esperado": True,
    },
    "SIM-04": {
        "nombre": "Protocolo inseguro simulado",
        "descripcion": "Evaluacion de registros sinteticos IoT.",
        "categoria": "Servicio inseguro",
        "esperado": True,
    },
    "SIM-05": {
        "nombre": "Variantes sinteticas",
        "descripcion": "Comparacion de representaciones de eventos.",
        "categoria": "Validacion de clasificacion",
        "esperado": True,
    },
    "SIM-06": {
        "nombre": "Actividad mixta",
        "descripcion": "Comparacion de casos normales y de prueba.",
        "categoria": "Evaluacion de precision",
        "esperado": None,
    },
    "SIM-07": {
        "nombre": "Reevaluacion de seguridad",
        "descripcion": "Comparacion antes y despues de una mitigacion.",
        "categoria": "Reevaluacion",
        "esperado": None,
    },
}


def listar_escenarios():
    return [
        {"id": identificador, **datos}
        for identificador, datos in ESCENARIOS.items()
    ]


def obtener_escenario(identificador):
    if identificador not in ESCENARIOS:
        raise ValueError("Escenario no reconocido.")

    return {
        "id": identificador,
        **ESCENARIOS[identificador],
    }
