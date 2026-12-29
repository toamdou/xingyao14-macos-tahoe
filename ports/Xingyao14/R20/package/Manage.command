#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
action=${1:-verify}
case "$action" in install|undo|verify|check) ;; *) exit 2;;esac
export TMPDIR=$PWD/.tmp
mkdir -p "$TMPDIR"
if [[ $action == check || $action == verify ]];then exec /usr/bin/python3 -IB manage.py "$action";fi
osascript - "$PWD" "$action" <<'APPLESCRIPT' | tr '\r' '\n'
on run argv
 set cmd to "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB manage.py " & quoted form of (item 2 of argv)
 do shell script cmd with administrator privileges with prompt ("星耀 R20 · " & (item 2 of argv) & " · 备份并切换控制中心、调度及睡眠管理。不写 EFI 或 NVRAM，不重启。")
end run
APPLESCRIPT
pkill -u "$(id -u)" -x XingyaoControlCenter || true
open /Applications/XingyaoControlCenter.app
