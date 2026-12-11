#!/usr/bin/env bash
set -euo pipefail

# Lanza el servidor dedicado de OpenMoHAA.
# Uso:
#   ./run_server.sh                 # Allied Assault (por defecto)
#   ./run_server.sh 1               # Spearhead
#   ./run_server.sh 2               # Breakthrough
#   GAME=0 CONFIG=server_opm.cfg ./run_server.sh

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$ROOT/bin/omohaaded"
GAME="${1:-${GAME:-0}}"          # 0=AA, 1=SH, 2=BT
CONFIG="${CONFIG:-server_opm.cfg}"

# Directorio donde están los datos del juego (main/ mainta/ maintt/ con los .pk3)
# Por defecto usa la carpeta del repo; cámbialo si tu MOHAA está en otro sitio.
BASE_PATH="${FS_BASEPATH:-$ROOT}"
# Directorio "home" donde se guardan logs/configs descargadas (por defecto ./home)
HOME_PATH="${FS_HOMEPATH:-$ROOT/home}"

if [ ! -x "$BIN" ]; then
  echo "No se encontró $BIN" >&2
  echo "Ejecuta primero: ./install.sh" >&2
  exit 1
fi

mkdir -p "$HOME_PATH/main"

# Si la config no está en home/main, copiamos la plantilla
if [ ! -f "$HOME_PATH/main/$CONFIG" ] && [ -f "$ROOT/$CONFIG" ]; then
  cp "$ROOT/$CONFIG" "$HOME_PATH/main/$CONFIG"
  echo "Copiada plantilla de config a $HOME_PATH/main/$CONFIG"
fi

echo "Iniciando OpenMoHAA dedicated server (com_target_game=$GAME)..."
echo "  fs_basepath=$BASE_PATH"
echo "  fs_homepath=$HOME_PATH"
echo "  config=$CONFIG"
echo ""

exec "$BIN" \
  +set fs_basepath "$BASE_PATH" \
  +set fs_homepath "$HOME_PATH" \
  +set com_target_game "$GAME" \
  +set dedicated 2 \
  +set net_port "${NET_PORT:-12203}" \
  +set net_qport "${NET_QPORT:-12203}" \
  +exec "$CONFIG"
