#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
action=${1:-extend}
case $action in
    extend|undo-extend) note='触控板加载顺序、动态调度和视频恢复，不改无线配置。' ;;
    airdrop|hotspot|undo-wireless) note='切换蓝牙补丁、AWDL 和无线启动参数，可能中断连接。' ;;
    *) exit 1 ;;
esac
osascript - "$PWD" "$action" "$note" <<'APPLESCRIPT' 2>&1 | tr '\r' '\n' | tee "${action}.log"
on run argv
    set cmd to "cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -I -B extension/apply.py " & quoted form of (item 2 of argv)
    do shell script cmd with administrator privileges with prompt ("星耀 R14 · " & (item 2 of argv) & "。" & (item 3 of argv) & "不会自动重启。")
end run
APPLESCRIPT
rc=$?
if [[ -p .extension-result ]]; then echo "$rc" > .extension-result; fi
exit "$rc"
