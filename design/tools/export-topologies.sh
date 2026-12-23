#!/usr/bin/env bash
# Render the overview and the HQ and DC cabling sheets with Draw.io Desktop.
set -euo pipefail
cd "$(dirname "$0")/../diagrams"
drawio=${DRAWIO_BIN:-/Applications/draw.io.app/Contents/MacOS/draw.io}
if [[ ! -x "$drawio" ]]; then
  echo "Set DRAWIO_BIN to the Draw.io Desktop executable." >&2
  exit 1
fi
out=$(mktemp -d)
export_page() {
  local file="$out/$3.png"
  "$drawio" --export --format png --scale "$4" --border 24 --page-index "$2" \
    --output "$file" "$PWD/$1.drawio"
  file "$file" | grep 'PNG image data'
}
# Draw.io Desktop 33 uses one-based page numbers. Use 2x to avoid clipped campus tables.
export_page logical-topology 1 logical-topology 2
if [[ "${1:-}" != "--logical-dc" ]]; then
  export_page physical-topology 2 physical-topology-hq 4
fi
export_page physical-topology 5 physical-topology-dc 4
# Replace previews only after all selected exports succeed.
mv "$out"/*.png .
rmdir "$out"
echo "Updated selected previews in $PWD"
