#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="${LAB_DIR:-$HOME/iot-security-lab}"

export LAB_DIR="$BASE"

if [[ "$EUID" -eq 0 ]]; then
    echo "[ERROR] Ejecute el instalador sin sudo."
    exit 1
fi

cd "$ROOT"

echo "============================================"
echo "          IOT SECURITY - ITLA"
echo "         Instalador del sistema v1.2"
echo "============================================"
echo

echo "[1/8] Verificando sistema operativo..."

if [[ ! -r /etc/os-release ]]; then
    echo "[ERROR] No se pudo identificar el sistema."
    exit 1
fi

source /etc/os-release

if [[ "${ID:-}" != "kali" ]]; then
    echo "[ERROR] Instalador preparado para Kali Linux."
    exit 1
fi

echo "[OK] Sistema: $PRETTY_NAME"

echo
echo "[2/8] Verificando conectividad..."

if ! curl -fsI --connect-timeout 10 \
    https://github.com >/dev/null; then
    echo "[ERROR] Verifique Internet y DNS."
    exit 1
fi

echo "[OK] Conectividad disponible."

sudo -v

echo
echo "[3/8] Verificando dependencias..."

PAQUETES=()

for paquete in \
    suricata \
    suricata-update \
    tcpdump \
    python3 \
    python3-venv \
    python3-pip \
    git \
    curl \
    ca-certificates
do
    estado="$(dpkg-query -W \
        -f='${Status}' "$paquete" 2>/dev/null || true)"

    if [[ "$estado" == "install ok installed" ]]; then
        echo "[OK] $paquete instalado."
    else
        PAQUETES+=("$paquete")
    fi
done

if command -v zeek >/dev/null 2>&1 ||
   [[ -x /opt/zeek/bin/zeek ]]; then
    echo "[OK] Zeek instalado."
else
    PAQUETES+=(zeek)
fi

if (( ${#PAQUETES[@]} > 0 )); then
    echo "Paquetes pendientes: ${PAQUETES[*]}"

    sudo apt-get update
    sudo apt-get install -y "${PAQUETES[@]}"
else
    echo "[OK] Todas las dependencias disponibles."
fi

echo
echo "[4/8] Preparando entorno Python..."

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
    python3 -m venv "$ROOT/.venv"
    echo "[OK] Entorno virtual creado."
else
    echo "[OK] Entorno virtual existente."
fi

PYTHON="$ROOT/.venv/bin/python"

"$PYTHON" -m pip install --upgrade pip
"$PYTHON" -m pip install -r "$ROOT/requirements.txt"
"$PYTHON" -m pip check

echo
echo "[5/8] Verificando reglas de Suricata..."

RULES="/var/lib/suricata/rules/suricata.rules"

if [[ ! -s "$RULES" ]]; then
    sudo suricata-update
else
    echo "[OK] Reglas existentes conservadas."
fi

echo
echo "[6/8] Preparando directorios..."

mkdir -p "$BASE"/{captures,results,export,evidence}

chmod 700 "$BASE"
chmod 700 "$BASE"/{captures,results,export,evidence}

if [[ ! -f "$ROOT/.env" ]]; then
    cp "$ROOT/.env.example" "$ROOT/.env"
    echo "[OK] Archivo .env creado."
else
    echo "[OK] Archivo .env existente conservado."
fi

chmod 600 "$ROOT/.env"
chmod +x "$ROOT/iniciar.sh"
chmod +x "$ROOT/scripts/"*.sh

echo
echo "[7/8] Ejecutando validaciones..."

for script in instalar.sh iniciar.sh scripts/*.sh; do
    bash -n "$script"
    echo "[OK] Sintaxis: $script"
done

"$PYTHON" -m py_compile \
    dashboard/app.py \
    dashboard/pruebas_locales.py \
    scripts/configurar_alcance.py

"$PYTHON" -m unittest discover -s tests -t .

sudo suricata -T -c /etc/suricata/suricata.yaml

bash "$ROOT/scripts/setup_sensor.sh"

echo
echo "[8/8] Verificando configuracion de IA..."

"$PYTHON" - <<'PY'
from configuracion import GEMINI_API_KEY, GEMINI_MODEL

if GEMINI_API_KEY:
    print("[OK] API de Gemini configurada.")
    print("Modelo:", GEMINI_MODEL)
else:
    print("[AVISO] API de Gemini pendiente.")
    print("Configure GEMINI_API_KEY en el archivo .env.")
    print("El monitoreo puede funcionar sin inteligencia artificial.")
PY

echo
echo "============================================"
echo "[OK] Instalacion completada."
echo "============================================"
echo
echo "Proyecto: $ROOT"
echo "Laboratorio: $BASE"
echo
echo "Para iniciar el sistema:"
echo "  cd \"$ROOT\""
echo "  ./iniciar.sh"
echo
echo "Utilice exclusivamente entornos autorizados."
