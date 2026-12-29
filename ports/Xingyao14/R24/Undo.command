#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash Install.command undo
cd ../R23
shasum -a256 -c SHA256SUMS >/dev/null
for f in observe.swift observe;do cp -p ../R24/before/$f "$f.next";mv "$f.next" "$f";done
shasum -a256 *.py *.command *.sh observe.swift observe build/ntidd XingyaoControlCenter.app/Contents/MacOS/XingyaoControlCenter > SHA256SUMS
launchctl kickstart -k gui/$(id -u)/local.xingyao.r23observe
