#!/bin/bash
set -eu
cd "$(dirname "$0")"
/usr/bin/python3 -IB idle.py "$1"
[[ $1 == install ]] || exit 0
[[ $(sysctl -n debug.phxfb_drr_hz) = 0 && $(sysctl -n debug.phxfb_drr) = 1 && $(sysctl -n debug.phx_hang_kills) = 0 ]] || exit 1
trap 'sysctl -w debug.phxfb_drr_hz=0' EXIT
sysctl -w debug.phxfb_drr_hz=48
sleep 1
sysctl debug.phxfb_drr_stat
sysctl -w debug.phxfb_drr_hz=0
trap - EXIT
sysctl debug.phxfb_drr_stat
/bin/bash '/Library/Application Support/Xingyao101/trial.sh' &
p=$!
for i in {1..6};do sleep 1;sysctl -n debug.phxfb_zerocopy debug.phxfb_zc_flips debug.phxfb_zc_faults;done
kill -TERM "$p" 2>/dev/null || :
wait "$p" || :
sysctl debug.phxfb_zerocopy debug.phxfb_zc_faults debug.phx_hang_kills debug.nvaccel_iop_fail
