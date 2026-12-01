#!/usr/bin/env bash
# Usage: render.sh <src.html> <out.png> [width]
# Renders at 2x. Height auto-detected by Chrome dump of document height.
set -euo pipefail
SRC="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; OUT="$2"; W="${3:-1800}"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TMP="$(mktemp -d)"
# Measure height: page writes document height into <title> via data-measure script.
H=$("$CHROME" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$TMP/p1" --window-size="$W,1000" \
   --virtual-time-budget=3000 --dump-dom "file://$SRC" 2>/dev/null | sed -n 's/.*data-h="\([0-9]*\)".*/\1/p' | head -1)
H=${H:-1200}
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$TMP/p2" --force-device-scale-factor=2 \
  --window-size="$W,$H" --virtual-time-budget=3000 --screenshot="$OUT" "file://$SRC" >/dev/null 2>&1
rm -rf "$TMP"
echo "rendered $OUT (${W}x${H} @2x)"
