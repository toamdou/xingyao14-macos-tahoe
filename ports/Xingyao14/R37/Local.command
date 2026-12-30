#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ -t 0 && -z ${SSH_CONNECTION:-} && $(stat -f %u /dev/console) == $(id -u) ]] || exit 2
echo '星耀 R37 · 备份 EFI 并更新 XY74Bringup 调频诊断与控制中心充电功率，保留 SSE。不会锁屏、断网或重启。请在本机验证管理员身份。'
seal=$(shasum -a256 SHA256SUMS | cut -d' ' -f1)
/usr/bin/sudo -k -- /bin/bash -ec 'export PATH=/usr/bin:/bin:/usr/sbin:/sbin
echo "$1  SHA256SUMS" | shasum -a256 -c -
shasum -a256 -c SHA256SUMS >/dev/null
exec /usr/bin/python3 -IB update.py "$2"' bash "$seal" "${1:-install}" 2>&1 | tee local.log
rc=$?
if [[ -p .result ]];then echo "$rc" > .result;fi
exit "$rc"
