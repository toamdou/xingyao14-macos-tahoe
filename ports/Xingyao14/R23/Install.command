#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|undo) ;; *) exit 2;;esac
printf '星耀 R23 · %s · 备份控制中心、电源和零拷贝服务，核对媒体冷态并尝试恢复。保留启动链，不重启。\n' "$action"
/usr/bin/sudo -k -- /usr/bin/python3 -IB deploy.py "$action"
/usr/bin/pkill -u "$(id -u)" -x XingyaoControlCenter || true
open /Applications/XingyaoControlCenter.app
