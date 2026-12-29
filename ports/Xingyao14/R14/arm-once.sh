#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
lib="$HOME/Library/Application Support/Xingyao-R14"
mkdir -p "$lib" "$HOME/Library/LaunchAgents"
install -m 700 first-login.sh "$lib/first-login.sh"
job="$HOME/Library/LaunchAgents/local.xingyao.r14-once.plist"
[[ ! -e $job && ! -L $job ]] || exit 1
python3 -I - "$job" "$lib/first-login.sh" "$(sysctl -n kern.bootsessionuuid)" <<'PY'
import sys,plistlib
with open(sys.argv[1],'xb') as f:
    plistlib.dump(dict(Label='local.xingyao.r14-once',RunAtLoad=True,
        ProgramArguments=['/bin/bash',sys.argv[2],sys.argv[3]]),f)
PY
plutil -lint "$job"
