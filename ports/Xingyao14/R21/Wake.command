#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|undo) ;; *) exit 2;;esac
osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /bin/bash wake.sh " & quoted form of (item 2 of argv) & " 2>&1") with administrator privileges with prompt "星耀 R21 · 备份唤醒配置，仅本次开机增加触控板 GPIO 8，保留电源键和原有唤醒源。"
end run
APPLESCRIPT
