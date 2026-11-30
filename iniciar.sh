#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="${LAB_DIR:-$HOME/iot-security-lab}"
PYTHON="$ROOT/.venv/bin/python"

export LAB_DIR="$BASE"

if [[ "$EUID" -eq 0 ]]; then
    echo "[ERROR] Ejecute el sistema sin sudo."
    exit 1
fi

if [[ ! -x "$PYTHON" ]]; then
    echo "[ERROR] Entorno virtual no encontrado."
    exit 1
fi

cd "$ROOT"

mkdir -p "$BASE"/{captures,results,export,evidence}

pausa() {
    echo
    read -r -p "Presione ENTER para continuar..." _
}

encabezado() {
    clear
    echo "============================================"
    echo "          IOT SECURITY - ITLA"
    echo "    Sistema integrado de monitoreo v1.2"
    echo "============================================"
    echo
}

verificar_sensor() {
    bash "$ROOT/scripts/setup_sensor.sh"
}

consultar_pruebas() {
    "$PYTHON" -c '
from dashboard.pruebas_locales import listar_pruebas
pruebas = listar_pruebas()
if not pruebas:
    print("No hay exportaciones completas.")
for prueba in pruebas:
    print(prueba)
'
}

verificar_integridad() {
    local prueba

    consultar_pruebas
    echo
    read -r -p "Nombre de la prueba: " prueba

    "$PYTHON" - "$prueba" <<'PY'
import sys
from dashboard.pruebas_locales import verificar_prueba

try:
    rutas = verificar_prueba(sys.argv[1])
    for ruta in rutas:
        print(f"[OK] {ruta.name}")
    print("[OK] Integridad SHA-256 verificada.")
except (OSError, ValueError) as error:
    print(f"[ERROR] {error}")
    sys.exit(1)
PY
}

abrir_dashboard() {
    echo "[INFO] Iniciando dashboard local..."
    echo "[INFO] http://127.0.0.1:8501"
    echo "[INFO] Ctrl+C para detener el servidor."

    "$PYTHON" -m streamlit run dashboard/app.py \
        --server.address 127.0.0.1 \
        --server.port 8501 \
        --browser.gatherUsageStats false
}

procesar_captura() {
    local caso="$1"
    local red="$2"
    local modo="${3:-}"
    local opciones=()

    if [[ "$modo" == "SI" ]]; then
        opciones+=(--lab-checksum)
    fi

    echo
    echo "[1/3] Procesando captura..."

    bash "$ROOT/scripts/analyze.sh" \
        "$caso" "$red" "${opciones[@]}" || return 1

    echo
    echo "[2/3] Exportando registros..."

    bash "$ROOT/scripts/export.sh" "$caso" || return 1

    echo
    echo "[3/3] Verificando exportacion..."

    "$PYTHON" - "$caso" <<'PY'
import sys
from dashboard.pruebas_locales import (
    listar_pruebas,
    verificar_prueba,
)

caso = sys.argv[1]
pruebas = [
    p for p in listar_pruebas()
    if p.startswith(caso + "-")
]

if not pruebas:
    sys.exit("[ERROR] Exportacion no encontrada.")

prueba = pruebas[0]

for ruta in verificar_prueba(prueba):
    print(f"[OK] {ruta.name}")

print(f"[OK] Prueba disponible: {prueba}")
PY
}

nueva_prueba() {
    local caso iface duracion red filtro modo
    local seleccion
    local interfaces=()

    verificar_sensor || return 1

    echo
    read -r -p "Identificador de prueba: " caso

    if [[ ! "$caso" =~ ^[a-zA-Z0-9_-]+$ ]]; then
        echo "[ERROR] Identificador invalido."
        return 1
    fi

    mapfile -t interfaces < <(
        ip -o link show up |
        awk -F': ' '{print $2}' |
        cut -d@ -f1 |
        grep -vx lo
    )

    if [[ "${#interfaces[@]}" -eq 0 ]]; then
        echo "[ERROR] No hay interfaces disponibles."
        return 1
    fi

    echo
    echo "Interfaces disponibles:"

    for i in "${!interfaces[@]}"; do
        printf "%s. " "$((i + 1))"
        ip -br -4 addr show dev "${interfaces[$i]}"
    done

    read -r -p "Seleccione la interfaz: " seleccion

    if [[ ! "$seleccion" =~ ^[1-9][0-9]{0,5}$ ]] ||
       (( seleccion > ${#interfaces[@]} )); then
        echo "[ERROR] Seleccion invalida."
        return 1
    fi

    iface="${interfaces[$((seleccion - 1))]}"

    read -r -p "Duracion en segundos [60]: " duracion
    duracion="${duracion:-60}"

    if [[ ! "$duracion" =~ ^[1-9][0-9]{0,3}$ ]] ||
       (( duracion > 3600 )); then
        echo "[ERROR] Duracion invalida."
        return 1
    fi

    echo
    echo "Redes disponibles:"
    ip -4 route show dev "$iface"
    echo

    read -r -p "Subred autorizada (CIDR): " red

    red="$("$PYTHON" -c \
        'import ipaddress,sys; print(ipaddress.IPv4Network(sys.argv[1], strict=False))' \
        "$red")" || return 1

    filtro="$("$PYTHON" \
        "$ROOT/scripts/configurar_alcance.py" \
        "$red")" || return 1

    if [[ -z "$filtro" ]]; then
        echo "[ERROR] No se genero un filtro."
        return 1
    fi

    echo
    echo "Interfaz: $iface"
    echo "Subred: $red"
    echo "Filtro: $filtro"
    echo

    read -r -p "Ajuste checksum de laboratorio virtual [SI/NO]: " modo

    modo="${modo^^}"

    if [[ "$modo" != "SI" && "$modo" != "NO" ]]; then
        echo "[ERROR] Responda SI o NO."
        return 1
    fi

    bash "$ROOT/scripts/capture.sh" \
        "$iface" "$duracion" "$caso" "$filtro" || return 1

    procesar_captura "$caso" "$red" "$modo" || return 1

    echo
    echo "[OK] Flujo de prueba completado."
    echo "Seleccione la prueba en el dashboard."
}

captura_existente() {
    local caso red modo

    echo "Capturas disponibles:"
    find "$BASE/captures" -maxdepth 1 \
        -type f -name "*.pcap" -printf '%f\n'

    echo
    read -r -p "Identificador sin extension .pcap: " caso
    read -r -p "Subred autorizada (CIDR): " red
    read -r -p "Ajuste checksum de laboratorio [SI/NO]: " modo

    if [[ "$modo" != "SI" && "$modo" != "NO" ]]; then
        echo "[ERROR] Responda SI o NO."
        return 1
    fi

    procesar_captura "$caso" "$red" "$modo"
}

while true; do
    encabezado

    echo "1. Realizar nueva prueba"
    echo "2. Analizar captura existente"
    echo "3. Consultar pruebas almacenadas"
    echo "4. Verificar integridad de registros"
    echo "5. Abrir dashboard web"
    echo "6. Verificar estado del sensor"
    echo "0. Salir"
    echo

    read -r -p "Seleccione una opcion: " OPCION

    case "$OPCION" in
        1)
            nueva_prueba || echo "[ERROR] Prueba no completada."
            pausa
            ;;
        2)
            captura_existente || echo "[ERROR] Analisis no completado."
            pausa
            ;;
        3)
            consultar_pruebas || echo "[ERROR] Consulta fallida."
            pausa
            ;;
        4)
            verificar_integridad || echo "[ERROR] Verificacion fallida."
            pausa
            ;;
        5)
            abrir_dashboard || true
            ;;
        6)
            verificar_sensor || echo "[ERROR] Revise el sensor."
            pausa
            ;;
        0)
            echo "Sistema finalizado."
            exit 0
            ;;
        *)
            echo "Opcion invalida."
            pausa
            ;;
    esac
done
