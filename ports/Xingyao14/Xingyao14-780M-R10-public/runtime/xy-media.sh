#!/bin/bash
# This job is started by phxboot only after the 90 second boot canary.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
D="$G/vcnup"
readval(){ sysctl -n "debug.$1" 2>/dev/null; }
healthy(){
    [[ ! -e "$G/phxboot-off" && ! -e /var/db/phxboot.pending && ! -e "$G/xy-first-boot" &&
       $(readval phx_hang_kills) = 0 && $(readval nvaccel_iop_ok) =~ ^[1-9][0-9]*$ ]]
}
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) exit 0;; esac
healthy || exit 0
if [[ ! -e "$D/off" && ! -e "$G/repair-media" ]]; then /bin/bash "$D/vcnboot.sh"; fi
av1(){
    local cap=0
    if [[ $(readval phxvcn) = 1 && $(readval phxmmvm) = 1 && ! -e "$G/av1-hw-off" && ! -e /Library/GPUBundles/phxva-off && ! -e /Library/GPUBundles/phxav1-off ]]; then cap=1; fi
    sysctl -w debug.phx_av1_cap="$cap"
}
av1
/bin/bash "$G/xy-gating.sh"
[[ ! -e "$D/off" ]] || exit 0
prev=$(readval phxs0ix_sleeps)
while [[ ! -e "$D/off" && ! -e "$G/phxboot-off" ]]; do
    sleep 5
    cur=$(readval phxs0ix_sleeps)
    [[ $cur =~ ^[0-9]+$ && $prev =~ ^[0-9]+$ ]] || { prev=$cur; continue; }
    if [[ -e "$G/repair-media" ]]; then
        rm -f "$G/repair-media"
        [[ ! -e /Library/GPUBundles/phxva-off ]] || continue
    else ((cur>prev)) || continue; fi
    prev=$cur
    sleep 4
    healthy && [[ $(readval phxvcn) = 0 && ! -e /var/db/vcnboot.pending && ! -e "$D/off" ]] || continue
    [[ $(readval phx_pm_state) = 1 && $(readval phx_pm_gfxoff) =~ ^[01]$ ]] || continue
    touch /var/db/vcnboot.pending || exit 1
    sync
    if sysctl -w debug.phx_pm_gfxoff=0 && [[ $(readval phx_pm_gfxoff) = 0 ]]; then
        /bin/bash "$D/vcnwake.sh"
    fi
    rm -f /var/db/vcnboot.pending
    av1
    echo "VCN=$(readval phxvcn) MMVM=$(readval phxmmvm)" > "$G/ctl/repair-status"
    /bin/bash "$G/xy-gating.sh"
    [[ $(readval phxvcn) = 1 && $(readval phxmmvm) = 1 ]] || { touch "$D/off"; exit 1; }
done
