#!/usr/bin/env bash
set -euo pipefail

# Instala/actualiza los binarios del servidor dedicado de OpenMoHAA (Linux amd64)
# Uso: ./install.sh [version]
# Ejemplo: ./install.sh v0.82.1

REPO="openmoh/openmohaa"
VERSION="${1:-latest}"
INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$INSTALL_DIR/bin"
TMP_DIR="$(mktemp -d)"

cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

arch="$(uname -m)"
case "$arch" in
  x86_64|amd64) asset_arch="amd64" ;;
  aarch64|arm64) asset_arch="arm64" ;;
  armv7l|armhf) asset_arch="armhf" ;;
  i686|i386) asset_arch="i686" ;;
  *) echo "Arquitectura no soportada automáticamente: $arch" >&2; exit 1 ;;
esac

if [ "$VERSION" = "latest" ]; then
  echo "Obteniendo última versión..."
  VERSION="$(curl -fsSL "https://api.github.com/repos/${REPO}/releases/latest" | python3 -c "import sys,json; print(json.load(sys.stdin)['tag_name'])")"
fi

ASSET="openmohaa-${VERSION}-linux-${asset_arch}.zip"
URL="https://github.com/${REPO}/releases/download/${VERSION}/${ASSET}"

echo "Descargando $URL ..."
curl -fL --progress-bar -o "$TMP_DIR/$ASSET" "$URL"

echo "Extrayendo en $BIN_DIR ..."
mkdir -p "$BIN_DIR"
unzip -qo "$TMP_DIR/$ASSET" -d "$TMP_DIR/extracted"

# El zip puede contener una carpeta raíz; copiamos su contenido
shopt -s dotglob
src="$TMP_DIR/extracted"
# si hay un solo directorio dentro, úsalo
entries=("$TMP_DIR/extracted"/*)
if [ ${#entries[@]} -eq 1 ] && [ -d "${entries[0]}" ]; then
  src="${entries[0]}"
fi
cp -r "$src"/* "$BIN_DIR"/

chmod +x "$BIN_DIR"/omohaaded "$BIN_DIR"/openmohaa "$BIN_DIR"/launch_openmohaa_* 2>/dev/null || true
chmod +x "$BIN_DIR"/omohaaded 2>/dev/null || true

echo ""
echo "Instalado OpenMoHAA $VERSION en: $BIN_DIR"
echo "Binario del servidor: $BIN_DIR/omohaaded"
