#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR="$PWD/../资料/核查/tmp"
loaded=$(kmutil showloaded 2>/dev/null)
for uuid in A5CDB962-978A-3C2E-AE39-0F8E741369BF BF838101-E50C-34D2-BA23-41C299166146 005C5979-F8BF-32F0-A93C-DC176B5AEA24 E8BF8B59-7582-4F4D-80B5-F98707239585;do grep -i "$uuid" <<<"$loaded";done
ioreg -rc PhxBringup -d1 | grep '"phx-build" = 82$'
[[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && ! -e /Users/Shared/gpu/phxboot-off ]]
for key in phx_hang_kills nvaccel_iop_fail;do [[ $(sysctl -n debug.$key) = 0 ]];done
sysctl debug.phxfb_drr_stat debug.phxfb_gamma_stat debug.phxs0ix_clpc_down_hold_us debug.phx_pm_gfxoff_delay_ms debug.phx_gcfault_stat debug.phxvcn_stat debug.phxs0ix_sleeps
python3 -IB metal.py check
./probe display
./host/test_v67_metal32_metalfx --system
./probe metal
./probe plain
