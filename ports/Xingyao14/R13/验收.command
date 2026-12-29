#!/bin/bash
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
sw_vers
sysctl kern.boottime
kmutil showloaded 2>/dev/null | grep -E 'PhxS0ix|PhxBringup|OpenUSB4|IntelBTPatcher|BTLEAdvFixup|IntelBluetoothFirmware'
ioreg -lw0 | grep -E '"(phx-build|XingyaoFADTVerified|XingyaoS0i3Trial|AMDMode|AMDUnplugChildren|AMDUnplugScanResult|Stage7_NetController)" = ' | sed 's/^[ |]*//'
for k in phxs0ix_ready phxs0ix_sleeps phxs0ix_s0i3_last_us phxs0ix_ioapic_wake phxs0ix_gpio_wake phxs0ix_pm1_sts_wake phxs0ix_gpe0_sts_wake phxs0ix_clpc phxs0ix_choose_cpu phx_pm_mode phx_pm_race_boosts phx_pm_race_drops phx_hang_kills phx_irq_stat; do
    sysctl "debug.$k"
done
launchctl print system/com.apple.bluetoothd | grep -E 'runs =|pid =|last exit code'
echo '本次启动最近 15 分钟，每类日志行数'
start=$(sysctl -n kern.boottime | awk '{print $4+0}')
min=$(($(date +%s)-900))
(( start >= min )) || start=$min
log show --style compact --start "$(date -r "$start" '+%Y-%m-%d %H:%M:%S')" --info --predicate 'process == "bluetoothd" OR process == "kernel" OR process == "powerd"' | awk '/reason=718/{bt++} /controller not ready .*CNR/{cnr++} /pci restore invalid deviceid/{pci++} /Requesting full wake/{full++} END{print "BT718",bt+0,"CNR",cnr+0,"PCI",pci+0,"FullWake requests",full+0}'
pmset -g log | grep -E 'Entering Sleep|DarkWake from|Wake from|FullWake' | tail -10
