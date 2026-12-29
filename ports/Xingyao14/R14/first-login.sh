#!/bin/bash
# Passive one-shot sampling. No GPU register reads, sleep assertions or service restarts.
set -u
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
dir="$HOME/Library/Logs/Xingyao-R14"
job="$HOME/Library/LaunchAgents/local.xingyao.r14-once.plist"
mkdir -p "$dir" || exit 1
boot=$(sysctl -n kern.bootsessionuuid) || exit 1
if [[ ${1:-} != test ]]; then
    [[ $boot != "${1:-}" ]] || exit 0
    if [[ -f $job && ! -L $job && $(plutil -extract ProgramArguments.2 raw -o - "$job") = "${1:-}" ]]; then unlink "$job"; fi
fi
out=$(mktemp -d "$dir/$boot.XXXXXX") || exit 1
echo "$out"
exec >"$out/samples.log" 2>&1
sysctl kern.boottime kern.osversion
kmutil showloaded 2>/dev/null | grep -Ei 'Phx|OpenUSB4|IntelBT|IntelBluetooth|BTLEAdv|VoodooInput|VoodooI2C|PanelBridge|ForbiddenItlwm'
snapshot(){
    date '+%F %T'
    launchctl print system/com.apple.bluetoothd | grep -E 'runs =|pid =|last exit code'
    sysctl -i debug.phxfb_vbl_n debug.phxfb_vbl_late_us_sum debug.phxfb_vbl_late_us_max debug.nvaccel_iop_fail debug.nvaccel_iop_copy_us debug.nvaccel_iop_copy_us_max debug.phx_pm_gfxclk debug.phx_pm_busy
    ps -C -o pcpu=,time=,comm= -p "$(pgrep -x WindowServer | head -1)"
    ioreg -rc PhxAMDFB -d1 | grep -E '"XingyaoAUXBrightness(Active|WriteOK|RequestedMilliNits)"'
    sysctl -i debug.phxs0ix_ready debug.phxs0ix_sleeps debug.phxs0ix_s0i3_last_us debug.phxs0ix_clpc debug.phxs0ix_choose_cpu debug.phxs0ix_clpc_therm_c debug.phx_pm_apu_mw debug.phx_pm_mode debug.phx_pm_soc_temp debug.phx_hang_kills debug.nvaccel_iop_ok debug.phxfb_deflash_tmo debug.phx_wake_fence_ok debug.phxvcn debug.phxmmvm
}
status(){
    sysctl -i debug.phxs0ix_clpc_idle_epp_ac debug.phxs0ix_clpc_idle_epp_dc debug.phx_pm_race_idle_cap debug.phx_pm_up debug.phx_pm_race_burst_subs debug.phx_pm_race_fast_ms debug.phx_pm_gfxoff_delay_ms
    driver=/Library/GPUBundles/NVMTLDriver.bundle/Contents/MacOS/NVMTLDriver
    if [[ $(shasum -a 256 "$driver" | awk '{print $1}') = bd3ed5d4b54b1a1976ba0e270ffb923456f2fd420cf649844e9545cd5179b1b9 ]]; then
        inode=$(stat -f %i "$driver")
        ws=$(pgrep -x WindowServer | head -1)
        awk -v inode="$inode" -v pid="$ws" '$2==pid && $8==inode && /\/NVMTLDriver$/ {print "R15 Metal v62 WindowServer PID",pid,"inode",inode; ok=1} END{if(!ok) print "R15 WindowServer mapping unconfirmed"}' /var/log/xingyao-gpu-status.txt
    fi
    ioreg -rc AppleBacklightDisplay -d1 | grep -E '"(DisplayVendorID|DisplayProductID|IODisplayEDID)"' | cut -c1-80
    ioreg -rc PhxAMDFB -d1 | grep -E '"(XYDDCReady|XYGammaFallback|XingyaoNativeRefreshMeasuredMilliHz|XingyaoOLEDSleepAvailable|PhxFBRefreshMilliHz)"'
    ioreg -lw0 | grep -E '"(phx-build|XingyaoFADTVerified|XingyaoS0i3Trial|XingyaoNative120Active|PhxFBDualRefreshEnabled|PhxFBScaledModesEnabled|XingyaoPanelBridgeEDID|XingyaoAUXBrightnessActive|AMDUnplugScanResult|AMDMode|Stage7_NetController)" = '
    sysctl -i debug.phxs0ix_ioapic_wake debug.phxs0ix_idle_stat debug.phxs0ix_blockers debug.phxs0ix_gpio_diag debug.phx_irq_stat
    pmset -g batt
}
snapshot
if [[ ${1:-} = test ]]; then status; exit 0; fi
for ((i=1;i<=90;i++)); do
    sleep 10
    snapshot
    if ((i==12 || i==90)); then status; fi
done
/usr/bin/log show --last boot --style compact --info --debug --predicate 'process IN {"kernel","bluetoothd","powerd","xywake"}' 2>"$out/log-errors" | awk '
 /STATUS 408/{v++} /STATUS 718/{s++} /LE_InitMultipleAdvertising failed/{a++}
 /BTCOEX_PROFILE.*FAIL/{b++} /controller not ready .*CNR/{c++} /pci restore invalid deviceid/{p++}
 /xywake\[|Requesting full wake|PhxS0ix:|PhxFB: modes:/{print}
 END{print "BT408",v+0,"BT718",s+0,"LEAdv",a+0,"Coex",b+0,"CNR",c+0,"PCI",p+0}' > "$out/events.log"
echo "log show exit ${PIPESTATUS[0]}"
