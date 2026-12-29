#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|undo) ;; *) exit 2;;esac
osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB touch.py " & quoted form of (item 2 of argv) & " 2>&1") with administrator privileges with prompt "星耀 R23 · 备份并更新 FT9365 触摸稳定检测，必要时重新连接生物识别服务。保留全部指纹与密码回退。"
end run
APPLESCRIPT
