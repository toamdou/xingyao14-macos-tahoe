#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
action=${1:-install}
case $action in install|verify|undo) ;; *) exit 64;; esac
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
seal=$(shasum -a256 SHA256SUMS | cut -d' ' -f1)
shasum -a256 -c SHA256SUMS >/dev/null
osascript - "$PWD" "$action" "$seal" <<'APPLESCRIPT' 2>&1 | tr '\r' '\n' | tee "$action.log"
on run argv
    set cmd to "cd " & quoted form of (item 1 of argv) & " && export PATH=/usr/bin:/bin:/usr/sbin:/sbin && echo " & quoted form of ((item 3 of argv) & "  SHA256SUMS") & " | shasum -a256 -c - && shasum -a256 -c SHA256SUMS >/dev/null && /usr/bin/python3 -IB install.py " & quoted form of (item 2 of argv)
    do shell script cmd with administrator privileges with prompt ("星耀 R32 · " & (item 2 of argv) & "。备份核验 EFI 和运行服务，更新三星 OLED、睡醒、无线和调度。不会重启、锁屏或断网。")
end run
APPLESCRIPT
