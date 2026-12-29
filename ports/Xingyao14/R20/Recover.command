#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash package/Manage.command check
osascript - "$PWD" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB recover.py") with administrator privileges with prompt "星耀 R20 · 备份当前安装，恢复同一系统版本的控制中心和电源管理，保留用户偏好。"
end run
APPLESCRIPT
pkill -u "$(id -u)" -x XingyaoControlCenter || true
open /Applications/XingyaoControlCenter.app
bash Audit.command
