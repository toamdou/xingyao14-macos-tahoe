#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ -t 0 && -z ${SSH_CONNECTION:-} && $(stat -f %u /dev/console) == $(id -u) ]] || exit 2
echo '星耀 R32 · 备份并更新 EFI 内屏和睡眠驱动、无线恢复及调度服务。不会锁屏、断网或重启。请在本机验证管理员身份。'
seal=$(shasum -a256 SHA256SUMS | cut -d' ' -f1)
/usr/bin/sudo -k -- /bin/bash -ec 'export PATH=/usr/bin:/bin:/usr/sbin:/sbin
echo "$1  SHA256SUMS" | shasum -a256 -c -
shasum -a256 -c SHA256SUMS >/dev/null
exec /usr/bin/python3 -IB install.py install' bash "$seal" 2>&1 | tee local.log
rc=$?
if [[ -p .result ]];then echo "$rc" > .result;fi
exit "$rc"
