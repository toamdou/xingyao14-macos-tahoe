#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
action=${1:-install}
case $action in install|verify|undo) ;; *) exit 1;; esac
osascript - "$PWD" "$action" <<'APPLESCRIPT' 2>&1 | tr '\r' '\n' | tee "$action.log"
on run argv
    set cmd to "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -I -B install.py " & quoted form of (item 2 of argv)
    do shell script cmd with administrator privileges with prompt ("星耀 R15 · " & (item 2 of argv) & "。Metal v62、动态调度和睡醒采样。核对 EFI 内屏驱动，不重启或退出登录。")
end run
APPLESCRIPT
rc=$?
if [[ -p .result ]]; then echo "$rc" > .result; fi
exit "$rc"
