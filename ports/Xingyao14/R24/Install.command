#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-install} in install|undo) ;; *) exit 2;; esac
osascript - "$PWD" "${1:-install}" <<'AS'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB idle.py " & quoted form of (item 2 of argv) & " 2>&1") with administrator privileges with prompt "星耀 R24 · 备份并更新或回退 EFI 中的 XY74Idle，增加待机握手与键盘背光读取，不重启。"
end run
AS
