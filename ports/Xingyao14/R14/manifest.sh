#!/bin/bash
# Run locally on the trusted build host after adding the board-specific files.
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C
[[ -s esp.id && -x ocvalidate && -s payload/base.py && -x payload/xywake ]]
tmp=$(mktemp "$PWD/.manifest.XXXXXX")
trap 'rm -f "$tmp"' EXIT
find payload -type f ! -name '._*' ! -name '.DS_Store' ! -path '*/__pycache__/*' | sort | while IFS= read -r item; do
    shasum -a 256 "$item"
done > "$tmp"
shasum -a 256 *.sh *.command update.py gpu_fix.py panel.py heads.py extension/*.sh extension/apply.py esp.id ocvalidate >> "$tmp"
shasum -a 256 -c "$tmp" >/dev/null
mv "$tmp" SHA256SUMS
