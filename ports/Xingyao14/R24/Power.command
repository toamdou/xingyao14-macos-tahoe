#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-install} in install) ;; *) exit 2;; esac
osascript - "$PWD" "${1:-install}" <<'AS'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB powerfix.py " & quoted form of (item 2 of argv) & " 2>&1") with administrator privileges with prompt "星耀 R24 · 备份电源脚本，兼容新旧两版驱动并恢复电源策略，不改 EFI。"
end run
AS
