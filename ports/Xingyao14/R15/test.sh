#!/bin/bash
set -eu
cd "$(dirname "$0")"
eval "$(sed -n '/^apply_clpc(){/,/^}/p; /^race_policy(){/,/^}/p; /^apply_race(){/,/^}/p' phxcppcd.sh)"
readval(){ echo -1; }
sysctl(){
    if [[ $1 = -n ]]; then printf '%s\n55\n40\n50\n' "$quiet"; return; fi
    case "$*" in
        *idle_epp_ac=-1*idle_epp_dc=-1*|*phxs0ix_clpc=1|*race_idle_cap=*phx_pm_up=55*burst_subs=40*fast_ms=50*) return 0;;
        *) return 1;;
    esac
}
for tier in auto sprint eco; do apply_clpc "$tier"; done
src='AC Power'; race_policy; [[ $quiet = 1400 && $delay = 40 ]]; apply_race
src='Battery Power'; race_policy; [[ $quiet = 1200 && $delay = 30 ]]; apply_race
printf 'header\nthread 85.0\n' | bash xy-spin.sh test
if printf 'header\nthread 84.9\nthread 32.1\n' | bash xy-spin.sh test; then exit 1; fi
echo 'PASS CLPC, race AC/DC, WindowServer threshold'
