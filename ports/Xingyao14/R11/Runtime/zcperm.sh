#!/bin/bash
# Persistent DCN zero-copy maintainer for Xingyao 14 R10 / R10.1.
# Renews the /var/run/xy101.trial lease recognised by local.phxcppcd with this
# daemon's PID so phxcppcd does not force debug.phxfb_zerocopy back to 0.
# Automatically reverts to SSE on page faults, GPU hangs, or frame stalls.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
L=/var/run/xy101.trial
STATUS="$G/zcperm-status"
LOG=/var/log/xingyao-zcperm.log
exec >>"$LOG" 2>&1
val(){ sysctl -n "debug.$1" 2>/dev/null; }
say(){ echo "$(date '+%F %T') zcperm: $*"; }
off(){
    sysctl -w debug.phxfb_zerocopy=0 >/dev/null 2>&1 || true
    rm -f "$L"
}
finish(){
    trap - EXIT TERM INT HUP
    off
    printf 'off %s\n' "$(date +%s)" > "$STATUS"
    say "stopped, SSE restored"
    exit 0
}
[[ ! -e "$G/zcperm-disable" && ! -e "$G/phxboot-off" ]] || exit 0
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) say "no xyphx=74, abort"; exit 1;; esac
session=$(sysctl -n kern.bootsessionuuid) || exit 1
ready(){
    local ws uuid
    [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && -s /var/run/xy101.ready ]] || return 1
    read -r ws uuid < /var/run/xy101.ready || return 1
    [[ $uuid = "$session" && $ws =~ ^[1-9][0-9]*$ && $(pgrep -x WindowServer | head -1) = "$ws" ]]
}
for ((i=0;i<360;i++)); do
    ready && break
    sleep 1
done
ready || { say "boot canary not cleared"; exit 1; }
[[ ! -e "$G/zcperm-disable" && ! -e "$G/phxboot-off" ]] || exit 0
[[ $(val phxfb_zerocopy) = 0 && $(val phxfb_zc_faults) = 0 && $(val phx_hang_kills) = 0 ]] || { say "unhealthy starting state"; exit 1; }
lease(){
    printf '%s %s\n' "$(( $(date +%s) + 60 ))" "$$" > "$L.$$" && mv -f "$L.$$" "$L"
}
trap finish EXIT TERM INT HUP
lease || exit 1
if ! sysctl -w debug.phxfb_zerocopy=1 >/dev/null 2>&1 || [[ $(val phxfb_zerocopy) != 1 ]]; then say "enable failed"; exit 1; fi
printf 'on %s\n' "$(date +%s)" > "$STATUS"
say "enabled pid=$$"

prev_frames=$(val nvaccel_iop_ok); stale=0
while :; do
    [[ ! -e "$G/zcperm-disable" && ! -e "$G/phxboot-off" ]] || { say "disable requested"; break; }
    faults=$(val phxfb_zc_faults); kills=$(val phx_hang_kills)
    live=$(val phxfb_zerocopy); frames=$(val nvaccel_iop_ok)
    [[ $faults =~ ^[0-9]+$ && $kills =~ ^[0-9]+$ && $live =~ ^[0-9]+$ && $frames =~ ^[0-9]+$ ]] || { say "invalid readback"; break; }
    if (( faults > 0 || kills > 0 || live != 1 )); then say "faults=$faults kills=$kills live=$live"; break; fi
    if [[ $frames = "$prev_frames" ]]; then stale=$((stale+1)); else stale=0; fi
    prev_frames=$frames
    # A static or sleeping desktop produces no frames. Require stalled queued work.
    if (( stale >= 12 )); then
        ready || { say "WindowServer changed"; break; }
        ring=$(val phx_ring_diag)
        if [[ $ring =~ pend=[1-9] ]]; then say "frame stall with pending work"; break; fi
        stale=0
    fi
    lease || break
    sleep 5
done
