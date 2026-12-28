#!/bin/bash
# R10.1 user-space service update for the verified R10 build.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
umask 022
cd "$(dirname "$0")"
if [[ $EUID != 0 ]]; then exec /usr/bin/sudo /bin/bash "$PWD/service.sh" "$@"; fi
G=/Users/Shared/gpu
B='/Library/Application Support/Xingyao101'
L=/Library/LaunchDaemons/local.xingyao.zc90.plist
action=$1
fail(){ echo "停止：$*" >&2; exit 1; }
[[ $(uname -m) = x86_64 && $(sw_vers -buildVersion) = 25G424 ]] || fail "仅限本机 25G424"
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) fail "需要正在运行的 R10";; esac
hash(){ /usr/bin/shasum -a 256 "$1" | awk '{print $1}'; }
trusted(){
    local meta
    [[ -d $1 && ! -L $1 ]] || return 1
    meta=$(stat -f '%u %Lp' "$1")
    [[ $meta =~ ^0[[:space:]]([0-7]{3,4})$ ]] && (( (8#${BASH_REMATCH[1]} & 022)==0 ))
}
for dir in "$G" "$G/ctl" "$G/hdmi"; do trusted "$dir" || fail "目录不安全 $dir"; done
[[ ! -L "$B" && ! -L "$L" ]] || fail "意外链接"
[[ $(hash "$G/phxboot.sh") = bcb8b86f737fa97ebba7a585e3a7057c8ad9c886a6cbdb5090017e052f34068c ]] || fail "启动脚本版本不同"
lock=/var/run/xy101-update.lock
mkdir "$lock" || fail "已有任务运行"
changing=0
files=(phxcppcd.sh xy-display.sh hdmi/hdmid.sh)
copy_file(){
    local target=$2 temp
    temp=$(mktemp "$target.XXXXXX") || return 1
    install -o root -g wheel -m "$3" "$1" "$temp" && cmp -s "$1" "$temp" && mv -f "$temp" "$target"
}
restore(){
    local rel
    for rel in "${files[@]}"; do copy_file "$B/original/${rel##*/}" "$G/$rel" 755 || return 1; done
    if [[ -e "$L" ]]; then launchctl bootout system/local.xingyao.zc90 >/dev/null 2>&1 || :; rm -f "$L"; fi
    rm -f "$G/ctl/xy101-wifi" "$G/ctl/xy101-profile" /var/run/xy101.ready /var/run/xy101.trial /var/run/xy101.stop
    mv "$B" "$B.removed-$(date +%Y%m%d-%H%M%S)"
}
cleanup(){
    local rc=$?
    trap - EXIT
    if ((changing)); then restore || echo "请保留备份 $B" >&2; fi
    rmdir "$lock" || :
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP
put_profile(){
    printf '%s\n' "$1" > "$lock/pref"
    copy_file "$lock/pref" "$G/ctl/xy101-profile" 644
    rm -f "$lock/pref"
}
force_off(){
    touch /var/run/xy101.stop
    if [[ $(sysctl -n debug.phxfb_zerocopy) != 0 ]]; then sysctl -w debug.phxfb_zerocopy=0; fi
    [[ $(sysctl -n debug.phxfb_zerocopy) = 0 ]] || fail "未确认 SSE"
}
if [[ $action != install ]]; then
    trusted "$B" && [[ -s "$B/manifest" ]] || fail "尚未安装"
fi
case "$action" in
install)
    [[ ! -e "$G/ctl/xy101-wifi" && ! -L "$G/ctl/xy101-wifi" && ! -e $B && ! -e $L && ! -e "$G/ctl/xy101-profile" && ! -L "$G/ctl/xy101-profile" ]] || fail "已安装或有残留"
    [[ $(cat "$G/ctl/zerocopy") = 0 && -f "$G/zerocopy-off" && $(sysctl -n debug.phxfb_zerocopy) = 0 ]] || fail "需要 R10 默认 SSE 状态"
    [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(sysctl -n debug.nvaccel_iop_ok) =~ ^[1-9][0-9]*$ ]] || fail "请等启动保护结束"
    /usr/bin/shasum -a 256 -c runtime.sha256
    plutil -lint runtime/trial.plist
    for f in runtime/*.sh; do /bin/bash -n "$f"; done
    old=(19a4f728a65a42f6c64e84f9507479f43d433bbc7b0cbe929989f8df67086521 d22332253ce193c5d98d0102674413a7efd00e06c107bd91678ea94cd204a8da 18d1294354e234b489e93916763f485f44e24281ea57cf3dc44f8d1fa8cfa09c)
    for i in 0 1 2; do
        rel=${files[$i]}
        [[ ! -L "$G/$rel" && $(hash "$G/$rel") = "${old[$i]}" ]] || fail "R10 文件不匹配 $rel"
    done
    mkdir "$B"; mkdir "$B/original"
    for rel in "${files[@]}"; do cp -p "$G/$rel" "$B/original/${rel##*/}"; cmp "$G/$rel" "$B/original/${rel##*/}"; done
    changing=1
    copy_file runtime/trial.sh "$B/trial.sh" 755
    copy_file runtime/trial.plist "$L" 644
    copy_file service.sh "$B/service.sh" 755
    for rel in "${files[@]}"; do copy_file "runtime/${rel##*/}" "$G/$rel" 755; done
    put_profile balanced
    (cd "$G"; /usr/bin/shasum -a 256 "${files[@]}") > "$B/manifest"
    (cd "$B/original"; /usr/bin/shasum -a 256 *.sh) > "$B/backup.sha256"
    sync; changing=0
    echo "R10.1 已安装。请正常重启一次，保持 GPU 加速。"
    ;;
speed|sharing|auto)
    printf "%s\n" "$action" > "$lock/pref"
    copy_file "$lock/pref" "$G/ctl/xy101-wifi" 644
    rm -f "$lock/pref"
    echo "Wi-Fi policy $action";;
balanced|cool|original) put_profile "$action"; echo "策略已保存，约 8 秒后查看实际值。";;
trial)
    [[ ! -e /var/run/xy101.trial && -s /var/run/xy101.ready ]] || fail "请先正常重启并等待 90 秒，或已有试验"
    rm -f /var/run/xy101.stop
    launchctl kickstart system/local.xingyao.zc90
    echo "已请求一次试验，以 /var/log/xy101-trial.log 为准。"
    ;;
off) force_off; echo 'SSE 已确认';;
remove)
    force_off
    [[ ! -e /var/run/xy101.trial ]] || fail "等待试验结束再卸载"
    (cd "$G"; /usr/bin/shasum -a 256 -c "$B/manifest")
    (cd "$B/original"; /usr/bin/shasum -a 256 -c "$B/backup.sha256")
    restore
    echo "已恢复 R10 脚本，请正常重启。"
    ;;
*) fail "不支持的操作";;
esac

