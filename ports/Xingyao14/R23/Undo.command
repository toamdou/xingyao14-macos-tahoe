#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ -e ~/Library/LaunchAgents/local.xingyao.r23observe.plist ]];then python3 -IB observer.py undo;fi
if cmp -s build/ntidd /usr/local/libexec/ntidd;then bash Touch.command undo;fi
bash Install.command undo
