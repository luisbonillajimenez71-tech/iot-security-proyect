#!/usr/bin/env bash
set -euo pipefail
umask 077

BASE="${LAB_DIR:-$HOME/iot-security-lab}"
CONFIG="/etc/suricata/suricata.yaml"

if [[ $# -lt 2 || $# -gt 3 ]]; then
    echo "Uso: bash analyze.sh ID_PRUEBA HOME_NET [--lab-checksum]"
    exit 1
fi

CASE_ID="$1"
HOME_NET="$2"
MODE="${3:-}"

if [[ ! "$CASE_ID" =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo "[ERROR] Identificador invalido."
    exit 1
fi

python3 -c 'import ipaddress,sys; ipaddress.ip_network(sys.argv[1], strict=False)' "$HOME_NET"

PCAP="$BASE/captures/$CASE_ID.pcap"

SURICATA_DIR="$BASE/results/$CASE_ID/suricata"
ZEEK_DIR="$BASE/results/$CASE_ID/zeek"

if [[ ! -s "$PCAP" ]]; then
    echo "[ERROR] Captura no encontrada."
    exit 1
fi

if [[ -e "$BASE/results/$CASE_ID" ]]; then
    echo "[ERROR] Ya existen resultados para esta prueba."
    echo "Conserve los anteriores o utilice otro ID."
    exit 1
fi

if command -v zeek >/dev/null 2>&1; then
    ZEEK_BIN="$(command -v zeek)"
elif [[ -x /opt/zeek/bin/zeek ]]; then
    ZEEK_BIN="/opt/zeek/bin/zeek"
else
    echo "[ERROR] Zeek no encontrado."
    exit 1
fi

SURICATA_ARGS=()
ZEEK_ARGS=()

case "$MODE" in
    "")
        ;;
    --lab-checksum)
        SURICATA_ARGS=(-k none)
        ZEEK_ARGS=(-C)
        echo "[AVISO] Ajuste de checksum para laboratorio virtual."
        ;;
    *)
        echo "[ERROR] Opcion desconocida."
        exit 1
        ;;
esac

mkdir -p "$SURICATA_DIR" "$ZEEK_DIR"

echo "========================================"
echo " IoT Security - Analisis de captura"
echo "========================================"

if [[ -n "${EXTRA_RULES:-}" ]]; then
    if [[ ! -r "$EXTRA_RULES" ]]; then
        echo "[ERROR] Archivo de reglas adicionales inaccesible."
        exit 1
    fi

    SURICATA_ARGS+=(-s "$EXTRA_RULES")
    echo "[INFO] Reglas adicionales: $EXTRA_RULES"
fi
echo "[1/2] Ejecutando Suricata..."

sudo suricata \
    -c "$CONFIG" \
    -r "$PCAP" \
    -l "$SURICATA_DIR" \
    --set "vars.address-groups.HOME_NET=[$HOME_NET]" \
    "${SURICATA_ARGS[@]}"
# Transferir la propiedad de los registros al usuario.
sudo chown -R "$(id -u):$(id -g)" "$SURICATA_DIR"

echo "[2/2] Ejecutando Zeek..."

(
    cd "$ZEEK_DIR"
    "$ZEEK_BIN" "${ZEEK_ARGS[@]}" \
        -r "$PCAP" LogAscii::use_json=T
)

if [[ ! -s "$SURICATA_DIR/eve.json" ]]; then
    echo "[ERROR] Suricata no genero registros."
    exit 1
fi

echo
echo "Resultados de Suricata:"
ls -lh "$SURICATA_DIR"

echo
echo "Resultados de Zeek:"
ls -lh "$ZEEK_DIR"

echo
echo "[OK] Analisis finalizado."
echo "Resultados: $BASE/results/$CASE_ID"
