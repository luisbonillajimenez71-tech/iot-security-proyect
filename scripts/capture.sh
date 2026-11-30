#!/usr/bin/env bash
set -euo pipefail
umask 077

BASE="${LAB_DIR:-$HOME/iot-security-lab}"

if [[ $# -ne 4 ]]; then
    echo "Uso: bash capture.sh INTERFAZ SEGUNDOS ID_PRUEBA FILTRO_BPF"
    exit 1
fi

IFACE="$1"
DURATION="$2"
CASE_ID="$3"
FILTER="$4"

if [[ ! "$CASE_ID" =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo "[ERROR] Identificador invalido."
    exit 1
fi

if [[ ! "$DURATION" =~ ^[1-9][0-9]{0,3}$ ]] || (( DURATION > 3600 )); then
    echo "[ERROR] Duracion permitida: 1 a 3600 segundos."
    exit 1
fi

if ! ip link show "$IFACE" >/dev/null 2>&1; then
    echo "[ERROR] Interfaz inexistente."
    exit 1
fi

if [[ -z "${FILTER// /}" ]]; then
    echo "[ERROR] Se requiere un filtro autorizado."
    exit 1
fi

mkdir -p "$BASE/captures"

PCAP="$BASE/captures/$CASE_ID.pcap"

if [[ -e "$PCAP" ]]; then
    echo "[ERROR] La captura ya existe."
    echo "Utilice otro identificador."
    exit 1
fi

echo "========================================"
echo " IoT Security - Captura de trafico"
echo "========================================"
echo "Interfaz: $IFACE"
echo "Duracion: $DURATION segundos"
echo "Prueba: $CASE_ID"
echo "Filtro: $FILTER"
echo "Destino: $PCAP"

read -r -p "Confirma que la captura esta autorizada [SI]: " CONFIRM

if [[ "$CONFIRM" != "SI" ]]; then
    echo "Captura cancelada."
    exit 1
fi

sudo -v

START="$(date --iso-8601=seconds)"
echo "Inicio: $START"

# Crear el archivo con permisos privados.
touch "$PCAP"
chmod 600 "$PCAP"

RC=0
sudo timeout --signal=INT "$DURATION" tcpdump \
    -Z "$(id -un)" \
    -i "$IFACE" -nn -s 0 \
    -w "$PCAP" "$FILTER" || RC=$?

if [[ "$RC" -ne 0 && "$RC" -ne 124 ]]; then
    echo "[ERROR] Captura interrumpida: codigo $RC"
    exit 1
fi

if [[ ! -s "$PCAP" ]]; then
    echo "[ERROR] No se genero una captura valida."
    exit 1
fi

# Verificar que el PCAP contiene paquetes.
if ! FIRST_PACKET="$(tcpdump -nn -r "$PCAP" -c 1 2>/dev/null)"; then
    echo "[ERROR] No se pudo leer la captura."
    exit 1
fi

if [[ -z "$FIRST_PACKET" ]]; then
    echo "[ERROR] No se capturaron paquetes."
    echo "Verifique la interfaz, el filtro y el trafico."
    echo "La captura se conserva como evidencia."
    echo "Utilice otro identificador para repetir la prueba."
    exit 1
fi

END="$(date --iso-8601=seconds)"

echo "Fin: $END"
echo "[OK] Captura finalizada."

ls -lh "$PCAP"
sha256sum "$PCAP"
