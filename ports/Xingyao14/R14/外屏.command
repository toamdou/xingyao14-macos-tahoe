#!/bin/bash
set -eu
cd "$(dirname "$0")"
case ${1:-} in hdmi|dp1|dp2|undo-heads) ;; *) echo '使用 hdmi、dp1、dp2 或 undo-heads。更换档位前先还原。'; exit 1;; esac
osascript - "$PWD" "$1" <<'APPLESCRIPT'
on run argv
    set commandText to "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -I -B heads.py " & quoted form of (item 2 of argv)
    do shell script commandText with administrator privileges with prompt ("星耀 R14 外屏 " & item 2 of argv & "，改变 EFI 外屏参数，重启后生效。")
end run
APPLESCRIPT
