#!/bin/bash
# Return success only for a saved sample. Keep the most recent capture private.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
umask 077
hot(){ awk 'NR>1 && $NF ~ /^[0-9]+([.][0-9]+)?$/ && $NF+0>=85 {found=1} END{exit !found}'; }
if [[ ${1:-} = test ]]; then hot; exit; fi
[[ $EUID = 0 && ! -e /Users/Shared/gpu/ctl/spin-off ]] || exit 1
pid=$(pgrep -x WindowServer | head -1)
[[ $pid =~ ^[1-9][0-9]*$ ]] || exit 1
ps -M -p "$pid" -o pcpu= | hot || exit 1
[[ $(ps -p "$pid" -o comm=) = */WindowServer ]] || exit 1
out=$(mktemp /var/log/xy-ws.XXXXXX)
trap 'rm -f "$out"' EXIT
/usr/bin/sample "$pid" 2 -mayDie -f "$out" >/dev/null 2>&1
[[ -s $out ]]
chmod 600 "$out"
mv -f "$out" /var/log/xingyao-wake-ws-last.txt
