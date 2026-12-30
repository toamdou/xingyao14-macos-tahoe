#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
if ! /usr/bin/python3 -IB -c 'import sys; assert sys.version_info >= (3,9)' 2>/dev/null; then
  echo '需要 Python 3.9+。请安装 Apple Command Line Tools 后重试。' >&2
  exit 1
fi
case "${1:-}" in
  --check|--probe|--export|--help|-h) exec /usr/bin/python3 -IB install.py "$@";;
esac
echo '星耀 14 · 请保留可启动救援盘。安装范围和安全影响请先阅读 README.md。'
if [[ ${1:-} != --undo ]]; then /usr/bin/python3 -IB install.py --probe "$@"; fi
exec /usr/bin/sudo /usr/bin/python3 -IB install.py "$@"
