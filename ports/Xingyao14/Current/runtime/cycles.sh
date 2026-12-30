#!/bin/bash
# Adapted from Wujie scripts/macos/launch_blender_cycles_metal.sh (MIT.txt).
set -eu
bin=${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}
[[ -x $bin ]] || { echo '未找到 Blender，请设置 BLENDER_BIN' >&2; exit 1; }
export CYCLES_METALRT=${CYCLES_METALRT:-1}
case $CYCLES_METALRT in 1) chip=M3;; 0) chip=M2;; *) exit 2;; esac
export PHX_MTL_DEVICE_NAME="${PHX_MTL_DEVICE_NAME:-Apple $chip (Radeon 780M)}"
export CYCLES_METAL_DISABLE_BINARY_ARCHIVES=${CYCLES_METAL_DISABLE_BINARY_ARCHIVES:-0}
exec "$bin" "$@"
