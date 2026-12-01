#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Construye el juego oscuro de capitaine-cursors con su propio build.sh,
# sin xcursorgen instalado: tools/bin va primero en el PATH.
set -euo pipefail

TOOLS="$(dirname "$(readlink -f "$0")")"
SRC="$TOOLS/../pointers/orig/capitaine-cursors"

# Our wrappers always go first: build.sh reads "inkscape -V" and fails
# when another wrapper prints anything before the version
PATH="$TOOLS/bin:$PATH"
# xcursorgen real, si está instalado, antes que el sustituto
if XCG="$(PATH="${PATH#"$TOOLS/bin:"}" command -v xcursorgen)"; then
  PATH="$(dirname "$XCG"):$PATH"
fi
export PATH

cd "$SRC"
# Solo el oscuro (sin la variante «White»)
rm -rf _build dist/dark
echo "== capitaine-cursors: dark"
# Salida de build.sh demasiado larga; solo errores
./build.sh -t dark > /dev/null

# Check that something was really built
n=$(find dist/dark/cursors -maxdepth 1 -type f 2>/dev/null | wc -l)
if [ "$n" -eq 0 ]; then
  echo "Build failed: no cursors in $SRC/dist/dark/cursors" >&2
  exit 1
fi
echo "Built $n cursors in $SRC/dist/dark"
