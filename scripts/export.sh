#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ "$EUID" -eq 0 ]]; then
    echo "[ERROR] Ejecute este script sin sudo."
    exit 1
fi
BASE="${LAB_DIR:-$HOME/iot-security-lab}"

if [[ $# -ne 1 ]]; then
    echo "Uso: bash export.sh ID_PRUEBA"
    exit 1
fi

CASE_ID="$1"

if [[ ! "$CASE_ID" =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo "[ERROR] Identificador invalido."
    exit 1
fi

SOURCE="$BASE/results/$CASE_ID"
DEST="$BASE/export/${CASE_ID}-$(date +%Y%m%d-%H%M%S)"

if [[ ! -s "$SOURCE/suricata/eve.json" ]]; then
    echo "[ERROR] Registros de Suricata no encontrados."
    exit 1
fi
if [[ ! -r "$SOURCE/suricata/eve.json" ]]; then
    echo "[ERROR] No hay permisos para leer eve.json."
    echo "Verifique el propietario de los registros."
    exit 1
fi

mkdir -p "$BASE/export"
mkdir "$DEST"

cp "$SOURCE/suricata/eve.json" "$DEST/eve.json"

for LOG in conn http dns notice ssl; do
    if [[ -s "$SOURCE/zeek/$LOG.log" ]]; then
        cp "$SOURCE/zeek/$LOG.log" "$DEST/zeek_$LOG.json"
    fi
done

echo "========================================"
echo " IoT Security - Exportacion"
echo "========================================"

echo "Prueba: $CASE_ID"
echo "Destino: $DEST"

(
    cd "$DEST"
    sha256sum ./*.json > SHA256SUMS.txt
)

echo
echo "Archivos exportados:"
ls -lh "$DEST"

echo
echo "Cantidad de registros:"

wc -l "$DEST"/*.json

echo
echo "[OK] Exportacion completada."
echo "Revise los datos antes de compartirlos."
