#!/bin/bash
cd "$(dirname "$0")" || exit 1
set -o pipefail
echo 'R14 会更新 EFI、AuxKC 和图形运行时，保留蓝牙、Wi-Fi 及控制中心。不会自动重启。'
bash 管理.command upgrade 2>&1 | tee upgrade.log
rc=$?
echo "安装退出码 $rc" | tee -a upgrade.log
if [[ -p .result ]]; then echo "$rc" > .result; fi
exit "$rc"
