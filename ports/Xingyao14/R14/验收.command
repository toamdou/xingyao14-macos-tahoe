#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
sysctl kern.boottime kern.osversion
k=$(kmutil showloaded 2>/dev/null)
grep -Ei 'PhxS0ix|PhxBringup|PanelBridge|PhxAccel|OpenUSB4|IntelBTPatcher|BTLEAdvFixup|IntelBluetoothFirmware' <<<"$k"
for id in 443AD183-69AA-3625-A113-52FB571C710D EB8E70E2-DF30-3D54-BBA1-90098B274713 73BAA08D-0F71-3459-A46A-0599919B7E42 AA06304E-5462-3C66-B087-FA73D7D63174; do
    grep -qi "$id" <<<"$k" || { echo "R14 未完整加载，缺少 $id"; exit 2; }
done
rc=0
panel=$(ioreg -rc PhxAMDFB -d1)
for prop in XYDDCReady XYGammaFallback XingyaoAUXBrightnessActive XingyaoOLEDSleepAvailable PhxFBDualRefreshEnabled; do
    grep -F "\"$prop\" = Yes" <<<"$panel" || { echo "未确认 $prop"; rc=1; }
done
grep 'XingyaoAUXBrightness\|PhxFBRefreshMilliHz\|XingyaoNativeRefreshMeasuredMilliHz' <<<"$panel"
if grep -q '"XingyaoAUXBrightnessWriteOK" = No' <<<"$panel"; then rc=1; fi
ioreg -rc AppleBacklightDisplay -d1 | grep -i '"IODisplayEDID" = <00ffffffffffff004c830342' | cut -c1-76 || { echo '未确认三星 SDC4203 EDID'; rc=1; }
sysctl debug.xingyao_scanout debug.nvaccel_iop_ok debug.nvaccel_iop_fail debug.phxfb_vbl_late_us_max || rc=1
head -1 /var/log/xingyao-gpu-status.txt
io=$(ioreg -lw0 | grep -E '"(phx-build|XingyaoFADTVerified|XingyaoS0i3Trial|AMDMode|AMDUnplugChildren|AMDUnplugScanResult|Stage7_NetController|XingyaoNative120Active|XingyaoPanelBridgeEDID|XingyaoAUXBrightnessActive|PhxFBVTotal|PhxFBHTotal)" = ')
echo "$io"
for check in '"phx-build" = 78' '"XingyaoFADTVerified" = Yes' '"XingyaoS0i3Trial" = Yes' '"XingyaoNative120Active" = Yes' '"XingyaoPanelBridgeEDID" = Yes'; do
    grep -Fq "$check" <<<"$io" || { echo "未确认 $check"; rc=1; }
done
for key in phxs0ix_ready phxs0ix_gpio_wake phxs0ix_ioapic_wake phxs0ix_sleeps phxs0ix_s0i3_last_us phxs0ix_pm1_sts_wake phxs0ix_gpe0_sts_wake phxs0ix_clpc phxs0ix_clpc_therm_c phxs0ix_choose_cpu phx_pm_mode phx_irq_stat phx_hang_kills phxfb_deflash_tmo phx_wake_fence_ok phxvcn_stat; do sysctl "debug.$key" || rc=1; done
launchctl print system/local.xingyao.xywake | grep 'state = running' || rc=1
launchctl print system/com.apple.bluetoothd | grep -E 'runs =|pid =|last exit code'
start=$(sysctl -n kern.boottime | awk '{print $4+0}')
min=$(($(date +%s)-900)); ((start>=min)) || start=$min
echo "统计起点 $(date -r "$start")"
/usr/bin/log show --style compact --start "$(date -r "$start" '+%Y-%m-%d %H:%M:%S')" --info --debug --predicate 'process IN {"bluetoothd","kernel","powerd","xywake"}' | awk '/STATUS 408/{a++} /STATUS 718/{b++} /controller not ready .*CNR/{c++} /pci restore invalid deviceid/{d++} /xywake\[/{print} END{print "BT408",a+0,"BT718",b+0,"CNR",c+0,"PCI",d+0; if(a+b+c+d) exit 1}' || rc=1
if [[ ${1:-} = media ]]; then
    [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(sysctl -n debug.phxvcn) = 1 && $(sysctl -n debug.phx_hang_kills) = 0 ]] || exit 3
    cd ../R14-Diagnostics || exit 4
    for f in libx264 libx265 libvpx-vp9 libsvtav1; do ./video "$f.mp4" || rc=1; done
    for f in h264 hevc av1; do ./encode "$f" || rc=1; done
fi
exit "$rc"
