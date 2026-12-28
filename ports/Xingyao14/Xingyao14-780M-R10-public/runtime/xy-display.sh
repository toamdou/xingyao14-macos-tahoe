#!/bin/bash
# Port of scripts/macos/phxcppcd.sh section 5. The kernel handles immediate SSE fallback.
set -u
G=/Users/Shared/gpu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
readval(){ sysctl -n "debug.$1" 2>/dev/null; }
status(){
    {
        echo "$(date) $*"
        sysctl debug.phxfb_zerocopy debug.phxfb_zc_flips debug.phxfb_zc_faults debug.phxfb_zc_flip_us debug.nvaccel_iop_ok
    } > "$G/xy-display.tmp" 2>&1
    mv -f "$G/xy-display.tmp" "$G/xy-display.txt"
}
fallback(){
    touch "$G/zerocopy-off" "$G/zc-failed"
    sysctl -w debug.phxfb_zerocopy=0
    echo "$(date) $*"
    status "$*"
    exit 0
}
if [[ -f "$G/ctl/zerocopy" ]]; then
    zc_ctl=""; IFS= read -r -n 64 zc_ctl < "$G/ctl/zerocopy" || :
    if [[ $zc_ctl = 0 ]]; then
        touch "$G/zerocopy-off"
        status "零拷贝已由 ctl 关闭（默认关闭）"
        echo "$(date) ctl/zerocopy=0，零拷贝保持关闭（SSE 送显）"
        exit 0
    fi
fi
echo "=== $(date)"
for ((i=0;i<90;i++)); do
    [[ ! -e "$G/phxboot-off" && ! -e "$G/zerocopy-off" ]] || exit 0
    frames=$(readval nvaccel_iop_ok)
    if [[ $frames =~ ^[0-9]+$ ]] && (( frames > 0 )); then break; fi
    sleep 1
done
(( i < 90 )) || exit 0
[[ $(readval phxfb_zc_faults) = 0 && $(readval phx_hang_kills) = 0 && $(readval phxfb_zerocopy) = 0 ]] ||
    { status "未满足零拷贝启动条件"; exit 0; }
sysctl -w debug.phxfb_zerocopy=1 || fallback "零拷贝请求被拒绝"
state=""
while :; do
    if [[ -e "$G/zerocopy-off" || -e "$G/phxboot-off" ]]; then exit 0; fi
    [[ $(readval phxfb_zc_faults) = 0 && $(readval phx_hang_kills) = 0 ]] || fallback "显示地址错误或 GPU 异常，请求退回 SSE"
    [[ $(readval phxfb_zerocopy) = 1 ]] || fallback "零拷贝未保持开启"
    flips=$(readval phxfb_zc_flips)
    [[ $flips =~ ^[0-9]+$ ]] || fallback "无法读取翻页计数"
    if (( flips > 0 )); then now="已观测到 DCN 零拷贝翻页"; else now="已请求零拷贝，尚无成功翻页"; fi
    if [[ "$state" != "$now" ]]; then echo "$(date) $now"; state=$now; fi
    status "$now"
    if (( flips > 0 )); then sleep 15; else sleep 3; fi
done

