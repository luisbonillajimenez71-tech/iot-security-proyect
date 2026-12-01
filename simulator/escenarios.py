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

ESCENARIOS.update({
    "SIM-08": {"nombre": "MQTT sin cifrar simulado", "descripcion": "Identificar comunicación IoT al puerto 1883.", "categoria": "Servicio IoT inseguro", "esperado": True},
    "SIM-09": {"nombre": "Anomalía de autenticación sintética", "descripcion": "Relacionar un aviso Zeek fabricado de intentos repetidos de autenticación.", "categoria": "Autenticación", "esperado": True},
    "SIM-10": {"nombre": "Comunicación IoT anómala sintética", "descripcion": "Representar mediante un aviso fabricado una comunicación inesperada.", "categoria": "Anomalía de comunicación", "esperado": True},
    "SIM-11": {"nombre": "Consulta DNS legítima", "descripcion": "Línea base UDP de un dispositivo ficticio.", "categoria": "Tráfico legítimo", "esperado": False},
    "SIM-12": {"nombre": "Servicio FTP sin cifrar simulado", "descripcion": "Clasificar una conexión sintética al puerto 21.", "categoria": "Servicio inseguro", "esperado": True},
})


def catalogo_visual(modalidad):
    """Ficha del catálogo: expectativas y límites sin prometer detección física."""
    if modalidad == "campo":
        from simulator.planificador_campo import CATALOGO
        return [{"Código": code, "Verificación": c["nombre"], "Objetivo": c["objetivo"],
                 "Modalidad": "Campo autorizado", "Resultado esperado": "Respuesta o error controlado; no implica vulnerabilidad",
                 "Limitaciones": "Requiere alcance y autorización. ICMP/HTTP/TLS no acreditan detección IDS ni vulnerabilidad."}
                for code, c in CATALOGO.items()]
    return [{"Código": code, "Escenario": c["nombre"], "Objetivo": c["descripcion"],
             "Modalidad": "Sintética offline", "Resultado esperado": "Clasificación positiva" if c["esperado"] is True else "Línea base negativa" if c["esperado"] is False else "Evaluación por caso",
             "Limitaciones": "Ocho puertos: FN pedagógico bajo umbral actual" if code == "SIM-05" else
                 "No implementa comparación experimental antes/después" if code == "SIM-07" else
                 "Aviso IDS fabricado; no valida un detector de autenticación/comportamiento" if code in ("SIM-09", "SIM-10") else
                 "Registros fabricados; no ejecuta tráfico ni demuestra eficacia de un IDS real"}
            for code, c in ESCENARIOS.items()]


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
