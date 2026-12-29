#!/bin/bash
# Persistent DCN zero-copy maintainer for Xingyao 14 R23.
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
    if [[ ${failed:-0} == 1 ]]; then touch "$G/zcperm-disable"; fi
    off
    printf 'off %s\n' "$(date +%s)" > "$STATUS"
    say "stopped, SSE restored"
    exit 0
}
[[ ! -e "$G/zcperm-disable" && ! -e "$G/phxboot-off" ]] || exit 0
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) say "no xyphx=74, abort"; exit 1;; esac
session=$(sysctl -n kern.bootsessionuuid) || exit 1
desktop(){
    local ws uuid
    [[ ! -e /var/db/phxboot.pending && -s /var/run/xy101.ready ]] || return 1
    read -r ws uuid < /var/run/xy101.ready || return 1
    [[ $uuid = "$session" && $ws =~ ^[1-9][0-9]*$ && $(pgrep -x WindowServer | head -1) = "$ws" ]]
}
ready(){ desktop && [[ ! -e /var/db/vcnboot.pending ]]; }
resume_safe(){
    ready && [[ ! -e $G/zcperm-disable && ! -e $G/phxboot-off && $(val phx_pm_state) == 1 && $(val phxfb_bl_dark) == 0 && $(val phxfb_zc_faults) == 0 && $(val phx_hang_kills) == 0 && $(val nvaccel_iop_fail) == 0 ]]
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
failed=1
trap finish EXIT
trap 'failed=0; finish' TERM INT HUP
lease || exit 1
if ! sysctl -w debug.phxfb_zerocopy=1 >/dev/null 2>&1 || [[ $(val phxfb_zerocopy) != 1 ]]; then say "enable failed"; exit 1; fi
printf 'on %s\n' "$(date +%s)" > "$STATUS"
say "enabled pid=$$"

pending=""; blocked=0; prev_frames=$(val nvaccel_iop_ok); stale=0; cycle=$(val phxs0ix_sleeps); last=$(date +%s)
while :; do
    [[ ! -e "$G/zcperm-disable" && ! -e "$G/phxboot-off" ]] || { say "disable requested"; break; }
    now=$(date +%s); current=$(val phxs0ix_sleeps)
    desktop || { say "desktop guard failed"; break; }
    if [[ $cycle != "$current" || -e /var/db/vcnboot.pending ]] || (( now-last > 15 )); then
        say "wake cycle=$current waiting for display and media"
        sysctl -w debug.phxfb_zerocopy=0 >/dev/null || break
        printf 'waiting %s\n' "$now" > "$STATUS"
        stable=0
        while desktop && [[ ! -e $G/zcperm-disable && ! -e $G/phxboot-off ]];do
            lease || break 2
            [[ $(val phxfb_zc_faults) == 0 && $(val phx_hang_kills) == 0 && $(val nvaccel_iop_fail) == 0 ]] || break 2
            if resume_safe;then stable=$((stable+1));else stable=0;fi
            (( stable >= 9 )) && break
            if [[ -e /var/db/vcnboot.pending ]] && (( $(date +%s)-now > 90 ));then say 'media timeout';break 2;fi
            sleep 1
        done
        resume_safe && ((stable>=9)) || break
        sysctl -w debug.phxfb_zerocopy=1 >/dev/null || break
        printf 'on %s\n' "$(date +%s)" > "$STATUS"
        cycle=$current; pending=""; blocked=0; stale=0
    fi
    last=$(date +%s)
    faults=$(val phxfb_zc_faults); kills=$(val phx_hang_kills)
    live=$(val phxfb_zerocopy); frames=$(val nvaccel_iop_ok)
    [[ $faults =~ ^[0-9]+$ && $kills =~ ^[0-9]+$ && $live =~ ^[0-9]+$ && $frames =~ ^[0-9]+$ ]] || { say "invalid readback"; break; }
    if (( faults > 0 || kills > 0 || live != 1 )); then say "faults=$faults kills=$kills live=$live"; break; fi
    if [[ $frames = "$prev_frames" ]]; then
        ring=$(val phx_ring_diag) || { say "ring unavailable";break; }
        token=""
        if [[ $ring =~ gfx\(r=1[[:space:]]pend=[1-9][0-9]*[[:space:]]wptr=[0-9]+[[:space:]]done=([0-9]+)[[:space:]]f=[0-9]+[[:space:]]old=([0-9]+) ]]; then
            token="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
        fi
        if [[ -n $token && $token = "$pending" ]];then blocked=$((blocked+1));else blocked=0;fi
        pending=$token
        if (( blocked >= 12 ));then say "frame stall with unchanged pending graphics fence";break;fi
    else pending="";blocked=0;fi
    prev_frames=$frames
    lease || break
    sleep 5
done
