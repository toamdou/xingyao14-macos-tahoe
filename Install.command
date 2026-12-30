#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
pkg='Xingyao14-All-R48-Offline-1.0.zip'
[[ -f "$pkg" ]] || { echo "请将 $pkg 放在脚本旁，或直接双击解压后的 Install.command。"; exit 1; }
echo '360fb16c8cab7a3d2e4c94e5bb029bc4810f802773c0051ee580b6d695bf44b8  Xingyao14-All-R48-Offline-1.0.zip' | /usr/bin/shasum -a 256 -c -
dir=$(/usr/bin/mktemp -d)
trap 'rm -rf "$dir"' EXIT
/usr/bin/unzip -q "$pkg" -d "$dir"
/bin/bash "$dir/Xingyao14-All-R48-Offline-1.0/Install.command" "$@"
