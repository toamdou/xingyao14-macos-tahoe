#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
umask 077
id=$(sysctl -n kern.bootsessionuuid)
out=$(mktemp -d "$PWD/$id.XXXXXX") || exit 1
echo '采集本次启动的内核环形缓冲区及电源、驱动状态，仅保存在私有诊断目录。'
trap 'if [[ -p .done ]]; then echo "$out" > .done; fi' EXIT
osascript -e 'do shell script "/sbin/dmesg" with administrator privileges with prompt "星耀 14 · 只读采集内核环形日志，不更改设置。"' | tr '\r' '\n' > "$out/kernel.log" || exit 1
kmutil showloaded > "$out/kexts" 2>&1
sysctl kern.boottime kern.osversion > "$out/boot"
sysctl -a | grep -E '^debug\.(phx|nvaccel)' > "$out/stats"
pmset -g assertions > "$out/assertions"
pmset -g therm > "$out/thermal"
pmset -g log > "$out/pm.log"
ioreg -a -l -w0 > "$out/io.plist"
launchctl print system/com.apple.bluetoothd > "$out/bt"
wc -l "$out/kernel.log"
