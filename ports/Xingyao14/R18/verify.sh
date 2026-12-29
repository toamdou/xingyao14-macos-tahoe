#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR="$PWD/tmp"
kmutil showloaded 2>/dev/null | grep -i 'PhxAccel .*EB116903-E304-346F-A370-02EAB941E03B'
[[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending ]]
sysctl debug.phxfb_drr_stat debug.phxfb_gamma_stat debug.phxfb_zerocopy debug.phxfb_zc_flips debug.phxfb_zc_faults debug.phxs0ix_sleeps debug.phxs0ix_s0i3_total_us debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3_rc debug.phxvcn_stat debug.phx_hang_kills debug.nvaccel_iop_fail
for f in /Users/Shared/gpu/r18-{gamma.log,wake.txt};do if [[ -r $f ]];then cat "$f";fi;done
[[ $(sysctl -n debug.phx_hang_kills) == 0 && $(sysctl -n debug.phxfb_zc_faults) == 0 && $(sysctl -n debug.nvaccel_iop_fail) == 0 ]]
./sample av1
./decode list
../R16/host/test_v67_metal32_metalfx --system
[[ -f /Users/Shared/gpu/r18-gamma-tested ]] || { echo 'Gamma not confirmed';exit 1; }
