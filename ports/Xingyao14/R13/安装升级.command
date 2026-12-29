#!/bin/bash
cd "$(dirname "$0")" || exit 1
echo '星耀 R13 · 升级深睡、GPU、USB4，切换至 IntelBTPatcher 对照配置，保留 Wi-Fi 和设备配对。不会自动重启。'
echo '管理员密码只在 macOS 系统窗口输入。'
set -o pipefail
bash 管理.command upgrade 2>&1 | tee upgrade.log
result=$?
echo "安装退出码 $result" | tee -a upgrade.log
if [[ -p .result ]]; then echo "$result" > .result; fi
exit "$result"
