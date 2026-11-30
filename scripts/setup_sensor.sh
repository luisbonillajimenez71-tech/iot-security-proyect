#!/usr/bin/env bash

set -euo pipefail

ERRORS=0

echo "========================================"
echo " IoT Security - Verificacion del sensor"
echo "========================================"
echo

check_command() {
    local name="$1"

    if command -v "$name" >/dev/null 2>&1; then
        echo "[OK] $name: $(command -v "$name")"
    else
        echo "[ERROR] $name no encontrado"
        ERRORS=$((ERRORS + 1))
    fi
}

echo "[1] Verificando herramientas"

check_command suricata
check_command tcpdump
check_command python3
check_command git

if command -v zeek >/dev/null 2>&1; then
    ZEEK_BIN="$(command -v zeek)"
elif [[ -x /opt/zeek/bin/zeek ]]; then
    ZEEK_BIN="/opt/zeek/bin/zeek"
else
    ZEEK_BIN=""
fi

if [[ -n "$ZEEK_BIN" ]]; then
    echo "[OK] Zeek: $ZEEK_BIN"
else
    echo "[ERROR] Zeek no encontrado"
    ERRORS=$((ERRORS + 1))
fi

echo
echo "[2] Verificando versiones"

if command -v suricata >/dev/null 2>&1; then
    suricata -V
fi

if [[ -n "$ZEEK_BIN" ]]; then
    "$ZEEK_BIN" --version
fi

echo
echo "[3] Verificando configuracion"

CONFIG="/etc/suricata/suricata.yaml"
RULES="/var/lib/suricata/rules/suricata.rules"

if [[ -r "$CONFIG" ]]; then
    echo "[OK] Configuracion de Suricata disponible"
else
    echo "[ERROR] Configuracion no encontrada o ilegible"
    ERRORS=$((ERRORS + 1))
fi

if [[ -s "$RULES" && -r "$RULES" ]]; then
    echo "[OK] Reglas de Suricata disponibles"
    echo "Reglas de alerta: $(grep -c '^alert ' "$RULES" || true)"
else
    echo "[ERROR] Archivo de reglas vacio o inaccesible"
    ERRORS=$((ERRORS + 1))
fi

echo
echo "[4] Interfaces de red disponibles"

ip -br addr

echo
echo "[5] Recursos del sistema"

free -h
df -h /

echo
echo "========================================"

if [[ "$ERRORS" -eq 0 ]]; then
    echo "[OK] Verificacion preliminar satisfactoria"
    echo "Confirme la interfaz y el alcance autorizado."
else
    echo "[ERROR] Se encontraron $ERRORS problemas."
    exit 1
fi

echo "========================================"
