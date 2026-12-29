#!/bin/bash
cd "$(dirname "$0")" || exit 1
echo '核对 R13 的 EFI、系统脚本和原版备份，恢复两个脚本的 755 权限。不会重启。'
set -o pipefail
bash 管理.command verify 2>&1 | tee verify.log
result=$?
if [[ -p .verified ]]; then echo "$result" > .verified; fi
exit "$result"
