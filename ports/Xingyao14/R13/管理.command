#!/bin/bash
set -eu
cd "$(dirname "$0")"
action=${1:-}
if [[ -z $action ]]; then
    echo 'core 安装核心升级，schedule 启用新版调度，bt 切换到 IntelBTPatcher。回退时在对应名称前加 undo-。'
    read -r -p '输入操作名称，回车取消 ' action
fi
case $action in verify|upgrade|core|bt|schedule|undo-core|undo-schedule|undo-bt) ;; *) exit 1;; esac
/usr/bin/osascript - "$PWD" "$action" <<'APPLESCRIPT'
on run argv
    set xyDir to quoted form of (item 1 of argv)
    set xyAction to item 2 of argv
    with timeout of 300 seconds
        set xyCommand to "cd " & xyDir & " && /usr/bin/python3 -I -B update.py " & quoted form of xyAction
        do shell script xyCommand with administrator privileges with prompt ("星耀 14 R13 · " & xyAction & "。备份并更新对应 EFI 或调度文件，不会自动重启。")
    end timeout
end run
APPLESCRIPT
