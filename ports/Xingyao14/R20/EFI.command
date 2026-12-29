#!/bin/bash
set -eu
cd "$(dirname "$0")"
osascript - "$PWD" <<'APPLESCRIPT'
on run argv
 do shell script ("cd " & quoted form of (item 1 of argv) & " && /usr/bin/python3 -IB efi.py") with administrator privileges with prompt "只读核对星耀 EFI、驱动与实载 UUID，完成后卸载本次挂载的分区。"
end run
APPLESCRIPT
