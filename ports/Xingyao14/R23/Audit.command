#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
rc=0
python3 -IB deploy.py check || rc=1
cmp build/ntidd /usr/local/libexec/ntidd || rc=1
codesign --verify --strict /usr/local/libexec/ntidd || rc=1
../R21/capability || rc=1
bash ../R21/WakeAudit.command || rc=1
python3 -IB report.py || rc=1
sysctl debug.phxs0ix_clpc debug.phxs0ix_choose_cpu debug.phxfb_zc_flips debug.phxvcn_stat || rc=1
exit "$rc"
