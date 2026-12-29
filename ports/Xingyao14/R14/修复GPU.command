#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
osascript - "$PWD" <<'APPLESCRIPT' 2>&1 | tee gpu-fix.log
on run argv
    do shell script "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -I -B gpu_fix.py" with administrator privileges with prompt "星耀 R14 修复 GPU 启动顺序，备份并撤销本次 PM 检查误触发的保护。不会重启或退出登录。"
end run
APPLESCRIPT
rc=$?
if [[ -p .result ]]; then echo "$rc" > .result; fi
exit "$rc"
