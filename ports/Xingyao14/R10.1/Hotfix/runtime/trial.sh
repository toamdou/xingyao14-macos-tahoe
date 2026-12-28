#!/bin/bash
# On-demand job. Nothing in this script enables zero copy persistently.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
L=/var/run/xy101.trial
S=/var/run/xy101.stop
status(){ echo "$(date '+%F %T') $*"; }
val(){ sysctl -n "debug.$1" 2>/dev/null; }
off(){
    sysctl -w debug.phxfb_zerocopy=0 >/dev/null 2>&1
    [[ $(val phxfb_zerocopy) = 0 ]]
}
finish(){
    trap - EXIT
    if off; then status "SSE restored"; else status "ERROR: unable to verify SSE"; fi
    rm -f "$L"
}
refuse(){ status "SKIP: $*"; exit 1; }
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) refuse profile;; esac
[[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && ! -e "$G/phxboot-off" && ! -e "$G/zc-failed" ]] || refuse pending
uid=$(stat -f %u /dev/console)
[[ $uid =~ ^[0-9]+$ && $uid -ge 501 ]] && pgrep -u "$uid" -x Finder >/dev/null || refuse login
ws=$(pgrep -x WindowServer | head -1)
[[ $ws =~ ^[1-9][0-9]*$ ]] || refuse WindowServer
session=$(sysctl -n kern.bootsessionuuid)
[[ -n $session && $(cat /var/run/xy101.ready 2>/dev/null) = "$ws $session" ]] || refuse "wait for stable WindowServer"
[[ $(cat "$G/ctl/zerocopy") = 0 && -f "$G/zerocopy-off" && $(val phxfb_zerocopy) = 0 ]] || refuse defaults
[[ $(val phxfb_zc_faults) = 0 && $(val phx_hang_kills) = 0 && $(val nvaccel_iop_ok) =~ ^[1-9][0-9]*$ ]] || refuse health
[[ ! -e $S ]] || refuse cancelled
start=$(date +%s)
end=$((start+90))
printf '%s %s\n' "$end" "$$" > "$L" || refuse lease
trap finish EXIT
trap 'exit 1' TERM INT HUP
# Independent timeout, even if the polling worker gets stuck.
( trap - EXIT TERM INT HUP; sleep 90
  if [[ $(cat "$L" 2>/dev/null) = "$end $$" ]]; then off; fi
) &
guard=$!
status "trial started; hard deadline $end"
sysctl -w debug.phxfb_zerocopy=1 || exit 1
prev=$(val nvaccel_iop_ok); stale=0
for ((tick=0;tick<90;tick++)); do
    now=$(date +%s)
    (( now >= start && now < end )) || break
    [[ ! -e $S && $(val phxfb_zerocopy) = 1 && $(val phxfb_zc_faults) = 0 && $(val phx_hang_kills) = 0 ]] || break
    [[ $(pgrep -x WindowServer | head -1) = "$ws" && $(stat -f %u /dev/console) = "$uid" ]] || break
    frame=$(val nvaccel_iop_ok)
    [[ $frame =~ ^[0-9]+$ ]] || break
    if [[ $frame = "$prev" ]]; then stale=$((stale+1)); else stale=0; fi
    if ((stale>=8)); then status "no new frames"; break; fi
    prev=$frame
    sleep 1
done
finish
kill "$guard" 2>/dev/null || :
