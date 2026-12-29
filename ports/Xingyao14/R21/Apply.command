#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|undo) ;; *) exit 2;;esac
osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB apply.py " & quoted form of (item 2 of argv) & " 2>&1") with administrator privileges with prompt "星耀 R21 · 备份并更新指纹重试服务，电池自动睡眠改为 15 分钟，保持 2 分钟熄屏。不改录入或认证规则。"
end run
APPLESCRIPT
