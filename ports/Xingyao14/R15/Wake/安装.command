#!/bin/bash
set -eu
cd "$(dirname "$0")"
osascript - "$PWD/apply.sh" <<'OSA'
on run argv
    do shell script "/bin/bash " & quoted form of (item 1 of argv) & " install" with prompt "备份并更新星耀 xywake 服务，唤醒时按无界顺序调用 forceWake 和 resumeDisplay。仅重启此服务。" with administrator privileges
end run
OSA
