#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
osascript - "$PWD" <<'APPLESCRIPT' 2>&1 | tee panel-fix.log
on run argv
    do shell script "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -I -B panel.py install" with administrator privileges with prompt "星耀 R14 备份并修复 EFI 内屏驱动，恢复 EDID、OLED 亮度和刷新率适配。不会自动重启。"
end run
APPLESCRIPT
rc=$?
if [[ -p .result ]]; then echo "$rc" > .result; fi
exit "$rc"
