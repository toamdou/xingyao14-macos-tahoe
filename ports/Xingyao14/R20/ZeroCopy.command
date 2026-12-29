#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|undo) ;; *) exit 2;;esac
osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB zc.py " & quoted form of (item 2 of argv)) with administrator privileges with prompt "星耀 R20 · 备份并更新零拷贝停帧判断，保留故障回退及手动关闭。"
end run
APPLESCRIPT
