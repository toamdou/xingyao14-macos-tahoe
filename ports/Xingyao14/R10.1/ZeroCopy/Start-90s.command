#!/bin/bash
# Interactive launcher only. The installed launchd worker holds the timer.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
umask 077
B='/Library/Application Support/Xingyao101'
G=/Users/Shared/gpu
stop(){ echo "$*" >&2; exit 1; }
[[ $(uname -s) = Darwin && $EUID != 0 ]] || stop '请从 macOS 的用户桌面运行'
[[ -s "$B/manifest" && -x "$B/trial.sh" && -s /var/run/xy101.ready ]] || stop '需要已安装的 R10.1，正常重启后等待 WindowServer 运行满 90 秒。原 R10 后台会立即关掉零拷贝。'
[[ ! -e /var/run/xy101.trial && $(sysctl -n debug.phxfb_zerocopy) = 0 ]] || stop '已有试验或当前未处于 SSE'
for key in phxfb_zerocopy phxfb_zc_flips phxfb_zc_faults nvaccel_iop_ok phx_hang_kills; do
    [[ $(sysctl -n "debug.$key") =~ ^[0-9]+$ ]] || stop "缺少计数器 $key"
done
echo '保存工作后再继续。可能灰屏或硬锁，硬锁时定时器无法执行。不会更改开机默认值。'
echo '正常约 90 秒后关闭，按 Ctrl+C 提前关闭。'
read -r -p '输入 YES 开始本次试验 ' ans
[[ $ans = YES ]] || exit 0
sudo -v
sudo launchctl print system/local.xingyao.zc90 >/dev/null || stop '未找到已安装的保护服务'
out="$HOME/Desktop/XY-ZeroCopy-$(date +%Y%m%d-%H%M%S).csv"
printf 'unix,enabled,flips,faults,scanouts,hangs,apu_mW\n' > "$out"
readval(){ sysctl -n "debug.$1" 2>/dev/null || printf NA; }
sample(){
    enabled=$(readval phxfb_zerocopy)
    flips=$(readval phxfb_zc_flips)
    faults=$(readval phxfb_zc_faults)
    frames=$(readval nvaccel_iop_ok)
    hangs=$(readval phx_hang_kills)
    printf '%s,%s,%s,%s,%s,%s,%s\n' "$(date +%s)" "$enabled" "$flips" "$faults" "$frames" "$hangs" "$(readval phx_pm_apu_mw)" | tee -a "$out"
}
sample
base=$flips
[[ $base =~ ^[0-9]+$ && $faults = 0 && $hangs = 0 ]] || stop '健康检查失败'
echo "$out"
cleanup(){
    rc=$?
    trap - EXIT INT TERM HUP
    sudo -n /bin/bash "$B/service.sh" off || sudo -n sysctl -w debug.phxfb_zerocopy=0 || :
    sample
    if [[ $enabled != 0 ]]; then echo '未能确认关闭，请立即运行 Stop.command'; exit 1; fi
    echo '已读回 SSE，Metal 保持原配置。'
    exit "$rc"
}
sudo /bin/bash "$B/service.sh" trial
trap cleanup EXIT
trap 'exit 130' INT TERM HUP
seen=0
for ((i=0;i<100;i++)); do
    sleep 1
    sample
    [[ $faults = 0 && $hangs = 0 && $flips =~ ^[0-9]+$ ]] || stop '计数器异常，退出'
    if [[ $enabled = 1 ]]; then seen=1
    elif ((seen)); then break
    elif ((i>=5)); then stop '没有观测到开启，查看 /var/log/xy101-trial.log'
    fi
done
if (( seen && flips>base )); then echo "实际零拷贝翻页增量 $((flips-base))"
else echo '未确认有成功翻页。'; exit 1; fi
