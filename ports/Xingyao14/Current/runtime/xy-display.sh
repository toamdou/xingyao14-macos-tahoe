#!/bin/bash
# phxboot starts this worker when releasing the framebuffer to WindowServer.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) exit 0;; esac
off(){
    local live
    live=$(sysctl -n debug.phxfb_zerocopy 2>/dev/null)
    if [[ $live = 1 ]]; then sysctl -w debug.phxfb_zerocopy=0 || return 1; fi
    [[ $(sysctl -n debug.phxfb_zerocopy 2>/dev/null) = 0 ]]
}
report(){
    {
        echo "$(date) $1"
        sysctl debug.phxfb_zerocopy debug.phxfb_zc_flips debug.phxfb_zc_faults debug.nvaccel_iop_ok
    } > "$G/xy-display.tmp"
    mv -f "$G/xy-display.tmp" "$G/xy-display.txt"
}
off && report "R10.1 SSE at release" || report "R10.1 could not verify SSE"
for ((i=0;i<60;i++)); do
    ws=$(pgrep -x WindowServer | head -1)
    [[ $ws =~ ^[1-9][0-9]*$ ]] && break
    sleep 1
done
[[ $ws =~ ^[1-9][0-9]*$ ]] || exit 1
sleep 90
off || { report "R10.1 zero-copy off verification failed"; exit 1; }
report "R10.1 SSE confirmed after 90 seconds"
if [[ $(pgrep -x WindowServer | head -1) = "$ws" ]]; then
    printf '%s %s\n' "$ws" "$(sysctl -n kern.bootsessionuuid)" > /var/run/xy101.ready
fi
