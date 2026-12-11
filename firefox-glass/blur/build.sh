#!/bin/sh
# Build the Firefox Glass blur helper (needs gcc and libx11-dev).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HOME/.local/share/mint-vision-firefox/lib}"
mkdir -p "$OUT"
gcc -O2 -Wall -fPIC -shared -o "$OUT/glass-blur.so" "$HERE/glass-blur.c" -ldl -lX11
echo "$OUT/glass-blur.so"
