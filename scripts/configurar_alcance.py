#!/usr/bin/env python3

import ipaddress
import sys


def preguntar(mensaje):
    print(mensaje, end="", file=sys.stderr, flush=True)
    return input().strip()


def mostrar(mensaje):
    print(mensaje, file=sys.stderr)


def solicitar_ip(red, mensaje):
    while True:
        try:
            ip = ipaddress.IPv4Address(preguntar(mensaje))

            if ip not in red:
                mostrar("[ERROR] IP fuera de la subred autorizada.")
                continue

            if red.prefixlen <= 30 and ip in (
                red.network_address,
                red.broadcast_address
            ):
                mostrar("[ERROR] IP no valida para un dispositivo.")
                continue

            return str(ip)

        except ValueError:
            mostrar("[ERROR] Direccion IPv4 invalida.")


def main():
    if len(sys.argv) != 2:
        mostrar("Uso: configurar_alcance.py SUBRED")
        return 1

    try:
        red = ipaddress.IPv4Network(
            sys.argv[1], strict=False
        )
    except ValueError:
        mostrar("[ERROR] Subred invalida.")
        return 1

    mostrar("")
    mostrar("========================================")
    mostrar(" Configuracion del alcance")
    mostrar("========================================")
    mostrar(f"Subred autorizada: {red}")
    mostrar("")
    mostrar("1. Dispositivos especificos")
    mostrar("2. Subred autorizada completa")
    mostrar("3. Comunicacion entre dos dispositivos")
    mostrar("0. Cancelar")

    opcion = preguntar("Seleccione una opcion: ")

    if opcion == "0":
        return 1

    if opcion == "1":
        while True:
            try:
                cantidad = int(
                    preguntar("Cantidad de dispositivos: ")
                )

                if 1 <= cantidad <= 254:
                    break

                mostrar("[ERROR] Cantidad permitida: 1 a 254.")

            except ValueError:
                mostrar("[ERROR] Introduzca un numero entero.")

        dispositivos = []

        while len(dispositivos) < cantidad:
            numero = len(dispositivos) + 1

            ip = solicitar_ip(
                red,
                f"IP del dispositivo {numero}: "
            )

            if ip in dispositivos:
                mostrar("[ERROR] IP duplicada.")
                continue

            dispositivos.append(ip)

        hosts = " or ".join(
            f"host {ip}" for ip in dispositivos
        )

        filtro = (
            f"ip and src net {red} and dst net {red}"
            f" and ({hosts})"
        )

    elif opcion == "2":
        filtro = (
            f"ip and src net {red} and dst net {red}"
        )

    elif opcion == "3":
        primero = solicitar_ip(red, "IP del primer equipo: ")

        while True:
            segundo = solicitar_ip(
                red, "IP del segundo equipo: "
            )

            if primero != segundo:
                break

            mostrar("[ERROR] Las IP deben ser diferentes.")

        filtro = (
            f"ip and host {primero} and host {segundo}"
        )

    else:
        mostrar("[ERROR] Opcion invalida.")
        return 1

    mostrar("")
    mostrar(f"Filtro generado: {filtro}")
    mostrar("Solo se permite monitoreo autorizado.")

    confirmacion = preguntar(
        "Confirma este alcance [SI/NO]: "
    )

    if confirmacion.upper() != "SI":
        mostrar("Operacion cancelada.")
        return 1

    print(filtro)
    return 0


if __name__ == "__main__":
    sys.exit(main())
