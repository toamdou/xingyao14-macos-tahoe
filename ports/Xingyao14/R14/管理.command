#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-}
if [[ -z $action ]]; then
    echo 'upgrade 从 R13 安装 R14，verify 核对安装，schedule 启用调度，undo-schedule 撤销调度，undo-upgrade 恢复 R13。'
    read -r -p '输入操作名称，回车取消 ' action
fi
case $action in verify|upgrade|undo-upgrade|schedule|sprint|eco|undo-schedule) ;; *) exit 1;; esac
/usr/bin/osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
    set xyDir to quoted form of (item 1 of argv)
    set xyAction to item 2 of argv
    with timeout of 300 seconds
        set xyCommand to "cd " & xyDir & " && /usr/bin/python3 -I -B update.py " & quoted form of xyAction
        do shell script xyCommand with administrator privileges with prompt ("星耀 14 R14 · " & xyAction & "。涉及 EFI、辅助内核集合、Metal、视频、唤醒服务及运行脚本。不会自动重启。")
    end timeout
end run
APPLESCRIPT
