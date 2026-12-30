#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
cd "$(dirname "$0")"
case "${1:-}" in
  --check|--probe|--export) exec ./XingyaoInstaller "$@" ;;
  ''|--esp|--undo) exec /usr/bin/sudo "$PWD/XingyaoInstaller" "$@" ;;
  *) echo 'Install.command [--check | --probe | --export DIR | --undo ID] [--esp diskNsM]' >&2; exit 2 ;;
esac
