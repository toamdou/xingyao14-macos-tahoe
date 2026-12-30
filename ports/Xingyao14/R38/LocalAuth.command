#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
umask 077
cd "$(dirname "$0")"
[[ $# == 2 ]] || exit 64
case "$1:$2" in
 30:install|30:undo) seal=edeab8e8a754e0617a178847a0d7dfd3ac5214273e679aa9d45fa816f51a3043; program=touch.py; label='FT9365 服务' ;;
 33:install|33:undo) seal=392b4df0b06c0d2d402df23df667a2de44960957acf60fa97bb7dc005df80254; program=pair.py; label='睡醒与无线服务' ;;
 34:install|34:undo) seal=06b2f88c68c0e21b91dda05625f4c7e5d277ed2567354951dad6c0fa42271c4f; program=update.py; label='调度与控制中心' ;;
 35:install|35:undo) seal=8449bb045ac3e545b39c035ccd1d18cc4efc79b26198a0b4eec97b8868b4526a; program=update.py; label='调度与控制中心' ;;
 36:install|36:undo) seal=27659486b682f6b193db85c75a21822cc2008278b51f7c7470f81f7edad9f258; program=update.py; label='送显保护与控制中心' ;;
 37:install|37:undo) seal=05c275f15eaa8314762e56d72ec454b4282c57ec56efc6f63cf4a4af648e0f63; program=update.py; label='EFI 显卡调频驱动与控制中心' ;;
 *) echo '不支持的维护操作';exit 64;;
esac
cd "../R$1"
printf '%s  SHA256SUMS\n' "$seal" | shasum -a256 -c - >/dev/null
shasum -a256 -c SHA256SUMS >/dev/null
[[ -t 0 && -t 1 && -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} && $EUID != 0 && $(stat -f %u /dev/console) == "$EUID" ]] || { echo '请从星耀本机已登录的终端发起维护。';exit 2; }
[[ $(sysctl -n debug.phxfb_bl_dark) == 0 ]] || exit 2
if ioreg -n Root -d1 | grep -q 'CGSSessionScreenIsLocked"=Yes';then exit 2;fi
verb=安装;[[ $2 != undo ]] || verb=回退
printf '星耀 R%s · %s%s。将运行 %s %s。\n' "$1" "$verb" "$label" "$program" "$2"
echo '使用 macOS 本机管理员验证。可使用密码，按 Control-C 取消。'
exec /usr/bin/sudo -k -- /bin/bash -ec '
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
printf "%s  SHA256SUMS\n" "$1" | shasum -a256 -c - >/dev/null
shasum -a256 -c SHA256SUMS >/dev/null
exec /usr/bin/python3 -IB "$2" "$3"' bash "$seal" "$program" "$2"
