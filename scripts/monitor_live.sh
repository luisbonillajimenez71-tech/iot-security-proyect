#!/usr/bin/env bash

set -euo pipefail
umask 077

# Un único propietario de la captura tras preparar el servicio web.
if [[ -f /etc/iot-security-sensor/policy.json ]]; then
    echo "[ERROR] Sensor administrado: utilice Monitor en vivo en la plataforma web."
    echo "No se inicia una segunda captura desde este script."
    exit 1
fi

BASE="${LAB_DIR:-$HOME/iot-security-lab}"

if [[ "$EUID" -eq 0 ]]; then
    echo "[ERROR] Ejecute sin sudo."
    exit 1
fi

echo "========================================"
echo " IoT Security - Monitor integrado"
echo "========================================"

ip -br -4 addr

DEFAULT_IFACE="$(ip -4 route show default |
    awk 'NR==1 {print $5}')"

read -r -p "Interfaz [$DEFAULT_IFACE]: " IFACE
IFACE="${IFACE:-$DEFAULT_IFACE}"

if ! ip link show "$IFACE" >/dev/null 2>&1; then
    echo "[ERROR] Interfaz invalida."
    exit 1
fi
if [[ ! "$IFACE" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}$ ]] || [[ "$IFACE" == "any" ]]; then
    echo "[ERROR] Nombre de interfaz no permitido."
    exit 1
fi

read -r -p "Duracion en segundos [120]: " DURATION
DURATION="${DURATION:-120}"

if [[ ! "$DURATION" =~ ^[1-9][0-9]{0,3}$ ]] ||
   (( DURATION > 600 )); then
    echo "[ERROR] Duracion permitida: 1 a 600."
    exit 1
fi

echo
echo "Introduzca exclusivamente un filtro BPF autorizado."

read -r -p "Filtro: " FILTER

if [[ -z "${FILTER// /}" ]]; then
    echo "[ERROR] Filtro obligatorio."
    exit 1
fi

tcpdump -d "$FILTER" >/dev/null

echo
echo "Interfaz: $IFACE"
echo "Duracion: $DURATION"
echo "Filtro: $FILTER"

read -r -p "Confirma la autorizacion [SI]: " CONFIRM

[[ "$CONFIRM" == "SI" ]] || exit 1

sudo -v

LIVE="$BASE/live"
IDS="$LIVE/suricata"

mkdir -p "$IDS"

chmod 700 "$LIVE" "$IDS"

exec 9>"$LIVE/monitor.lock"

if ! flock -n 9; then
    echo "[ERROR] Ya existe una sesion integrada."
    exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
ARCHIVE="$BASE/live-history/$STAMP"

mkdir -p "$ARCHIVE"

if [[ -f "$LIVE/trafico.log" ]]; then
    mv "$LIVE/trafico.log" "$ARCHIVE/"
fi

if [[ -f "$IDS/eve.json" ]]; then
    mv "$IDS/eve.json" "$ARCHIVE/"
fi

echo "[INFO] Iniciando Suricata..."
PCAP_CONFIG="$(mktemp "$LIVE/pcap-no-promisc.XXXXXX.yaml")"
printf '%%YAML 1.1\n---\npcap:\n  - interface: %s\n    promisc: no\n  - interface: default\n    promisc: no\n' "$IFACE" > "$PCAP_CONFIG"

timeout --signal=INT --kill-after=15 \
"$DURATION" sudo -n suricata \
    --pcap="$IFACE" \
    -c /etc/suricata/suricata.yaml \
    --include "$PCAP_CONFIG" \
    -l "$IDS" \
    --user="$(id -un)" \
    --group="$(id -gn)" \
    --set unix-command.enabled=no \
    "$FILTER" \
    > "$LIVE/suricata-console.log" 2>&1 &

IDS_PID=$!

echo "[INFO] Iniciando captura de paquetes..."

timeout --signal=INT --kill-after=10 \
"$DURATION" sudo -n tcpdump \
    -Z "$(id -un)" \
    -p -i "$IFACE" -nn -tttt -q -l \
    "$FILTER" \
    > "$LIVE/trafico.log" &

CAP_PID=$!

detener() {
    kill -INT "$CAP_PID" "$IDS_PID" \
        2>/dev/null || true
}

trap detener INT TERM
trap detener EXIT

echo
echo "[INFO] Inicio solicitado. Revise las salidas de ambos sensores."
echo "[INFO] Consulte Monitor en vivo."
echo "[INFO] Ctrl+C para detener."

RC_IDS=0
RC_CAP=0

wait "$IDS_PID" || RC_IDS=$?
wait "$CAP_PID" || RC_CAP=$?

echo "[INFO] Codigo Suricata: $RC_IDS"
echo "[INFO] Codigo tcpdump: $RC_CAP"

if (( (RC_IDS == 0 || RC_IDS == 124) && (RC_CAP == 0 || RC_CAP == 124) )); then
    echo "[INFO] Sesion finalizada; el codigo 124 corresponde al plazo de timeout."
else
    echo "[ERROR] Un sensor termino con un codigo no esperado. Se conservan los registros."
    exit 1
fi

