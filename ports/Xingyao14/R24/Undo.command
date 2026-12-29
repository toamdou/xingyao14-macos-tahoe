#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash Install.command undo
cd ../R23
shasum -a256 -c SHA256SUMS >/dev/null
for f in observe.swift observe SHA256SUMS;do cp -p ../R24/before/$f "$f.next";mv "$f.next" "$f";done
launchctl kickstart -k gui/$(id -u)/local.xingyao.r23observe
