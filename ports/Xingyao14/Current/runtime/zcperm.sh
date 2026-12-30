#!/bin/bash
# Persistent DCN zero-copy maintainer for Xingyao 14 R36.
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
# gq[1] is retired at submission. pend includes completed entries until q.head advances.
# Compare decimal strings without signed Bash arithmetic on uint64_t sequence numbers.
xy_fence_sample(){
    local LC_ALL=C ring=$1 frames=$2 dark=$3 completed oldest next
    local pattern='^gfx\(r=1 pend=([0-9]+) wptr=([0-9]+) done=([0-9]+) f=([0-9]+) old=([0-9]+)/v([0-9]+)\)'
    [[ $frames =~ ^[0-9]+$ && $dark =~ ^[01]$ ]] || return 1
    if [[ $dark == 1 || $frames != "$prev_frames" ]];then
        pending='';blocked=0;return 0
    fi
    [[ $ring =~ $pattern ]] || return 1
    completed=${BASH_REMATCH[4]};oldest=${BASH_REMATCH[5]}
    next="${BASH_REMATCH[3]}/$completed/$oldest/${BASH_REMATCH[6]}"
    if [[ ${BASH_REMATCH[1]} == 0 || ${#completed} -gt ${#oldest} || ( ${#completed} -eq ${#oldest} && ( $completed == "$oldest" || $completed > $oldest ) ) ]];then
        pending='';blocked=0;return 0
    fi
    if [[ $pending == "$next" ]];then blocked=$((blocked+1));else blocked=0;fi
    pending=$next
}

while [[ $(val phxfb_bl_dark) == 1 ]];do
    ready && [[ ! -e $G/zcperm-disable && ! -e $G/phxboot-off ]] || exit 1
    sleep 5
done
resume_safe || { say "display not ready";exit 1; }
failed=1
trap finish EXIT
trap 'failed=0; finish' TERM INT HUP
lease || exit 1
if ! sysctl -w debug.phxfb_zerocopy=1 >/dev/null 2>&1 || [[ $(val phxfb_zerocopy) != 1 ]]; then say "enable failed"; exit 1; fi
printf 'on %s\n' "$(date +%s)" > "$STATUS"
say "enabled pid=$$"

pending=""; blocked=0; prev_frames=$(val nvaccel_iop_ok); cycle=$(val phxs0ix_sleeps); last=$(date +%s)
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
        sysctl -w debug.phxfb_zerocopy=1 >/dev/null && [[ $(val phxfb_zerocopy) == 1 ]] || break
        printf 'on %s\n' "$(date +%s)" > "$STATUS"
        cycle=$current; pending=""; blocked=0; prev_frames=$(val nvaccel_iop_ok)
    fi
    last=$(date +%s)
    faults=$(val phxfb_zc_faults); kills=$(val phx_hang_kills)
    live=$(val phxfb_zerocopy); frames=$(val nvaccel_iop_ok)
    [[ $faults =~ ^[0-9]+$ && $kills =~ ^[0-9]+$ && $live =~ ^[0-9]+$ && $frames =~ ^[0-9]+$ ]] || { say "invalid readback"; break; }
    if (( faults > 0 || kills > 0 || live != 1 )); then say "faults=$faults kills=$kills live=$live"; break; fi
    dark=$(val phxfb_bl_dark); failed_frames=$(val nvaccel_iop_fail)
    [[ $failed_frames == 0 ]] || { say "IOP failure or unreadable counter";break; }
    ring=''
    if [[ $dark == 0 && $frames == "$prev_frames" ]];then
        ring=$(val phx_ring_diag) || { say "ring unavailable";break; }
    fi
    xy_fence_sample "$ring" "$frames" "$dark" || { say "unrecognised display or graphics sample";break; }
    if ((blocked == 1 || blocked == 12));then
        say "graphics wait intervals=$blocked frames=$frames dark=$dark flips=$(val phxfb_zc_flips) ${ring%% cmp*}"
    fi
    if ((blocked >= 12));then say "frame stall with unfinished graphics fence";break;fi
    prev_frames=$frames
    lease || break
    sleep 5
done
