#!/usr/bin/env bash
# launch_blender_cycles_metal.sh — Launch Blender 4.5+ with Cycles Metal GPU (SW-BVH default, bit-exact)
# on MECHREVO WUJIE 14 (AMD Radeon 780M / PhxNativeMetal M10A + M9E).
#
# Notes:
#   - Default mode uses SW-BVH (CYCLES_METALRT=0, "Apple M2 (Radeon 780M)"), which is bit-exact
#     vs CPU (MAE=0.00/255, PSNR=83.8 dB) and ~2.5x faster than MetalRT on Radeon 780M.
#   - Experimental MetalRT (CYCLES_METALRT=1, PHX_MTL_DEVICE_NAME="Apple M3 (Radeon 780M)") runs
#     RDNA 3 HW BVH4 primary/bounce traversal, but Cycles shadow_all rays currently omit shadows
#     pending M10B dynamic [[intersection(triangle)]] payload callbacks.
#
# Usage:
#   bash $(cd "$(dirname "$0")/../.." && pwd)/scripts/macos/launch_blender_cycles_metal.sh [Blender args...]
#   CYCLES_METALRT=0 bash $(cd "$(dirname "$0")/../.." && pwd)/scripts/macos/launch_blender_cycles_metal.sh [Blender args...]

set -euo pipefail

BLENDER_BIN="${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [[ ! -x "$BLENDER_BIN" ]]; then
    echo "ERROR: Blender binary not found at $BLENDER_BIN" >&2
    exit 1
fi

export PHX_MTL_DEVICE_NAME="${PHX_MTL_DEVICE_NAME:-Apple M2 (Radeon 780M)}"
export CYCLES_METALRT="${CYCLES_METALRT:-0}"
# Keep Cycles binary archives off so PhxNativeMetal's native SHA-256 .phxaco disk cache manages GFX11 ISA directly.
export CYCLES_METAL_DISABLE_BINARY_ARCHIVES="${CYCLES_METAL_DISABLE_BINARY_ARCHIVES:-1}"

exec "$BLENDER_BIN" "$@"
