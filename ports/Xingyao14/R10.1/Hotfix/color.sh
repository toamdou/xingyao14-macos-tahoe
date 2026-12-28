#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID != 0 && $(uname -s) = Darwin ]] || exit 1
F="$HOME/Library/ColorSync/Profiles/SDC4203-EDID.icc"
[[ -f SDC4203-EDID.icc && ! -L "$F" ]] || exit 1
if [[ -e "$F" ]]; then cmp -s "$F" SDC4203-EDID.icc || { echo "同名配置不同，未覆盖"; exit 1; }; fi
if [[ $1 = remove ]]; then rm -f "$F"; echo "已移除当前用户的参考配置"; exit 0; fi
[[ $1 = add ]] || exit 1
mkdir -p "$HOME/Library/ColorSync/Profiles"
install -m 644 SDC4203-EDID.icc "$F"
echo "已添加 OLED 参考配置。请在显示器设置中手动选择 Xingyao SDC4203 OLED - EDID SDR。"
open 'x-apple.systempreferences:com.apple.Displays-Settings.extension' || :
