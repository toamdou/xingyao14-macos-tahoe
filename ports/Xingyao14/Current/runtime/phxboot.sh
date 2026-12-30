#!/bin/bash
# R9 uses an explicit boot argument. Recover with the saved CPU configuration.
G=/Users/Shared/gpu; export HOME=/Users/Shared
LOG=/var/log/phxboot.log; MARK=/var/db/phxboot.pending; OFF=$G/phxboot-off
ALLOW=/Library/GPUBundles/nvmtl-allow.txt; DR=/Library/Logs/DiagnosticReports
exec >>"$LOG" 2>&1
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) echo "No XY74 boot profile, skipped"; exit 0;; esac
echo "== $(date '+%F %T') phxboot"
release() { sysctl -w debug.phxfb_hold=0 >/dev/null 2>&1; }
apps_only() { printf '# phxboot: Metal for the built-in test tools only\n' > $ALLOW; }
# every process gets the Metal device; WindowServer too once the accelerator is armed (NullMoth's own default list).
# Denied ("-name", before "*"): the background neural-network users. mediaanalysisd (Photos analysis, which starts by
# itself on an idle Mac on power) ran Espresso convolution kernels and hung the GPU within seconds (2026-10-21), and
# Spotlight and photoanalysisd load the same MPS/Espresso kernels; on the CPU they only take longer.
# iconservicesagent was denied once too, for flat yellow/green icons; that was the plugin's storage-texture aliasing
# (fixed 2026-10-21).
DENY="mediaanalysisd photoanalysisd Spotlight"
all_apps() { { printf '# phxboot: Metal for every app%s\n' "$1"; for d in $DENY; do printf -- '-%s\n' "$d"; done
               printf '*\n'; [ -z "$2" ] || printf '%s\n' "$2"; } > $ALLOW; }
m2_fail() {
    touch "$OFF" "$G/phx-native-off"
    rm -f "$MARK" "$G/phx-native-windowserver"
    echo "FAIL: $1. Restore CPU config from XY74-rescue." >/var/log/xingyao-gpu-status.txt
    apps_only
    sysctl -w debug.phxagdc=0
    release
    sync
    exit 1
}
gpu_fail() { m2_fail "$1"; }
# PhxAMDFB comes from the Aux KC, which loads well after PhxBringup: wait for the panel's framebuffer (PhxAMDFB, or
# IONDRV when PhxAMDFB was not armed) before telling which one took it
wait_fb() { for i in $(seq 1 450); do ioreg -rc IOFramebuffer -d0 | grep -q 'class ' && break; sleep 0.2; done; }
if [ -e "$OFF" ]; then echo "kill switch present: nothing to do"; release; exit 0; fi
if [ -e "$MARK" ]; then m2_fail "previous attempt incomplete"; fi
for i in $(seq 1 300); do ioreg -rc PhxBringup -d0 | grep -q '"phx-build"' && break; sleep 0.2; done
wait_fb
M2=0
for i in $(seq 1 75); do
    if sysctl -n debug.phxagdc >/dev/null 2>&1; then M2=1; break; fi
    if ! ioreg -rc PhxAMDFB -d0 | grep -q PhxAMDFB; then break; fi
    sleep 0.2
done
ioreg -l | grep -q '"phx-build"' || { [ $M2 = 1 ] && m2_fail "PhxBringup not loaded"; echo "PhxBringup not loaded"; exit 0; }
echo "PhxAMDFB on the panel: $M2"
[[ $M2 = 1 ]] || m2_fail "no framebuffer, check -phxfbon and AuxKC"
echo "STARTING: $(date)" >/var/log/xingyao-gpu-status.txt
touch "$MARK"; sync
if [ "$M2" = 1 ]; then
    [ -f "$G/phx-native-windowserver" ] && [ ! -e "$G/phx-native-off" ] || m2_fail "Native gate"
    panel=$(ioreg -r -c PhxAMDFB -l -w0 -d1)
    grep -q '"PhxFBWidth" = 2880' <<<"$panel" && grep -q '"PhxFBHeight" = 1800' <<<"$panel" || m2_fail "unexpected GOP mode"
fi
apps_only
# Build 78 registers kPmOids in newUserClient(), not in start(). Open the
# same read-only HUBP pitch probe used by bringup5 before touching PM knobs.
prepare_pm() {
    local attempt state
    for attempt in 1 2 3; do
        "$G/phxctl/phxctl" regs 0x3ac7 >/dev/null || return 1
        if sysctl -w debug.phx_pm_gfxoff=0 debug.phx_pm_cg=0 debug.phx_pm_mode=0; then
            state=$(sysctl -n debug.phx_pm_gfxoff debug.phx_pm_cg debug.phx_pm_mode) || return 1
            [[ $state = $'0\n0\n0' ]] && return 0
        fi
        sleep 0.1
    done
    return 1
}
prepare_pm || gpu_fail 'PM guard failed after PhxBringup client open'
sync
SDMA=1; [ -e "$G/gfxoff-off" ] && SDMA=0
(set -o pipefail; SDMA=$SDMA MC=1 CS=1 ADOPT=1 GFX=1 AG=1 bash $G/full.sh kiqsched | grep -E "^compute:|^gfx:|adopt") || gpu_fail "GPU bring-up failed"
$G/phxctl/mesboot claim || gpu_fail "accelerator claim failed"
# no BO cache flushing per submit/wait (the GPU maps system memory snooped): 41 fps window drag instead of 13, and no
# artifacts seen (2026-10-20)
sysctl -w debug.phxbos_flush=0 >/dev/null 2>&1
for i in $(seq 1 100); do ioreg -rc NMXAccel -d0 | grep -q NMXAccel && break; sleep 0.2; done
if ! ioreg -rc NMXAccel -d0 | grep -q NMXAccel; then
    gpu_fail "NMXAccel did not start"
fi
# NMXAccel::start() calls registerService() before nvaccelInstallSysctl() finishes; wait for sysctls before arming.
for i in $(seq 1 75); do
    if sysctl -n debug.nvaccelfb >/dev/null 2>&1 && sysctl -n debug.nvaccel_iop >/dev/null 2>&1; then break; fi
    sleep 0.2
done
if [ $M2 = 1 ]; then
    sysctl -w debug.nvaccelfb=1 >/dev/null || m2_fail "framebuffer preparation failed"; sleep 1
    sysctl -w debug.nvaccel_iop=1 >/dev/null || m2_fail "scanout preparation failed"; sysctl -w debug.nvaccelfb=3 >/dev/null || m2_fail "framebuffer arming failed"; sleep 1
    sysctl -w debug.phxagdc=1 >/dev/null || m2_fail "AGDC arming failed"; sleep 1
    # frames copied with SSE streaming loads (XMM saved around them): 1.0 ms a frame against 2.1 (2026-10-20)
    sysctl -w debug.nvaccel_iop_sse=1 >/dev/null
    # a copied frame completes on the next VBL tick, as a flip latches: fewer frames presented twice within one refresh
    # and then a skipped one (2026-10-21)
    sysctl -w debug.nvaccel_iop_vsync=1 >/dev/null 2>&1
    all_apps "; WindowServer composites on the 780M (armed only)" '!WindowServer'
    # WindowServer's process starts early but opens the panel only once GPUWrangler publishes the GPU, which the busy
    # hold delays. A panel opened before the arming (the hold timed out) stays black, and a restarted WindowServer then
    # asserts in CoreDisplay_CreateDisplayForCGXDisplayDevice and hangs: no way back but a reboot.
    ioreg -rc PhxAMDFB -d2 | grep -q IOFramebufferUserClient && m2_fail "WindowServer opened the panel before the arming"
    # crash reports and watchdog spins (WindowServer_..._userspace_watchdog_timeout.spin) both count
    before=$(ls $DR | grep -c '^WindowServer[-_]')
    release
    echo "armed and released at $(date '+%T'); agdc $(sysctl -n debug.phxagdc)"
    /bin/bash "$G/xy-display.sh" >>/var/log/xingyao-display.log 2>&1 &
    for ((t = 0; t < 90; t += 5)); do
        sleep 5
        n=$(( $(ls $DR | grep -c '^WindowServer[-_]') - before ))
        [ $n -ge 3 ] && m2_fail "WindowServer crashed or hung $n times on the 780M"
    done
    pgrep -qx WindowServer || m2_fail "no WindowServer"
    echo "WindowServer pid $(pgrep -x WindowServer), frames on the panel $(sysctl -n debug.nvaccel_iop_ok)"
else
    release
    all_apps " (WindowServer stays on the firmware framebuffer)" ""
fi
if [ "$M2" = 1 ]; then
    frames=$(sysctl -n debug.nvaccel_iop_ok 2>/dev/null)
    [[ $frames =~ ^[0-9]+$ ]] && (( frames > 0 )) || m2_fail "no completed desktop frames"
    {
        echo "WindowServer scanout OK, frames=$frames, $(date)"
        echo "星耀内屏已完成 $frames 次送显。"
        sysctl debug.phx_hang_kills debug.phx_gcfault_stat debug.phxfb_zerocopy
        ioreg -r -c PhxAMDFB -l -w0 -d1 | grep -E '"(PhxFB(Width|Height|HTotal|VTotal|RefreshMilliHz)|Xingyao[^"]*)"'
        ioreg -r -c AppleDisplay -w0 -l | grep 'IODisplayEDID' | cut -c1-100
    } >/var/log/xingyao-gpu-status.txt 2>&1
fi
rm -f "$MARK"; sync
echo "done $(date '+%T')"

# A GPU hang leaves WindowServer waiting on a fence until watchdogd kills it, and every WindowServer after it hangs the
# same way: the session is logged out and the screen stays black. There is no GPU reset yet, so two WindowServer
# reports within 5 minutes stop the service and record recovery instructions.
watch_hangs() {
    local base base_ips n n_ips now added added_ips previous=0
    base=$(ls "$DR" | grep -Ec '^WindowServer[-_].*\.(ips|spin)$')
    base_ips=$(ls "$DR" | grep -Ec '^WindowServer[-_].*\.ips$')
    local sleeper=''
    trap '[[ -z $sleeper ]] || kill "$sleeper" 2>/dev/null; exit 0' INT TERM
    while :; do
        sleep 15 & sleeper=$!
        wait "$sleeper" || :
        sleeper=''
        n=$(ls "$DR" | grep -Ec '^WindowServer[-_].*\.(ips|spin)$')
        n_ips=$(ls "$DR" | grep -Ec '^WindowServer[-_].*\.ips$')
        if [ "$n" -lt "$base" ] || [ "$n_ips" -lt "$base_ips" ]; then
            base=$n; base_ips=$n_ips; previous=0; continue
        fi
        added=$((n - base)); added_ips=$((n_ips - base_ips))
        base=$n; base_ips=$n_ips
        [ "$added" -gt 0 ] || continue
        now=$(date +%s)
        # A single watchdog event creates both a .ips and a .spin in the same poll window;
        # require >=2 .ips reports in one poll or 2 distinct events within 5 minutes.
        if [ "$added_ips" -ge 2 ] || { [ "$previous" -gt 0 ] && [ "$now" -ge "$previous" ] && [ $((now - previous)) -le 300 ]; }; then
            m2_fail "WindowServer hung twice"
        fi
        previous=$now
    done
}
if [ "$M2" = 1 ]; then
    (
        ws=$(pgrep -x WindowServer | head -1)
        if [[ -n "$ws" ]] && /usr/sbin/lsof -nP -p "$ws" 2>/dev/null | grep -F '/PhxGPU/Native/NVMTLDriver.bundle/Contents/MacOS/NVMTLDriver'; then
            echo "已确认 WindowServer 映射仓库原生 Metal 插件。"
        else
            echo "未从进程文件列表确认原生 Metal 插件加载，送显计数不能单独证明 Metal 正常。"
        fi
        /usr/sbin/system_profiler SPDisplaysDataType 2>/dev/null | grep -Ei 'Metal|Radeon|780M|2880|Refresh'
    ) >>/var/log/xingyao-gpu-status.txt 2>&1 &
    if [ ! -e "$OFF" ]; then
        launchctl kickstart system/local.vcnboot || /bin/bash "$G/xy-media.sh" >>/var/log/xingyao-media.log 2>&1 &
    fi
    watch_hangs
fi
