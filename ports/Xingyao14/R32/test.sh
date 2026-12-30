#!/bin/bash
set -euo pipefail
out=$(cd "$1" && pwd -P)
cd "$(dirname "$0")"
export TMPDIR="$out/tmp"
for n in test-ax test_board test_h255;do
 f="$out/idle/$n.cpp"; [[ $n != test-ax ]] || f=test-ax.cpp
 clang++ -std=c++17 -fsanitize=address,undefined -O1 "$f" -o "$TMPDIR/$n"
 "$TMPDIR/$n" "$out/../R21/tmp/FACP1.aml"
done
old="$out/../R28/payload/PhxS0ix.kext/Contents/MacOS/PhxS0ix"
new="$out/idle/build/PhxS0ix.kext/Contents/MacOS/PhxS0ix"
nm -uj "$old" | sort > "$TMPDIR/old"
nm -uj "$new" | sort > "$TMPDIR/new"
comm -13 "$TMPDIR/old" "$TMPDIR/new" > "$TMPDIR/imports"
if [[ -s $TMPDIR/imports ]];then
 [[ $(cat "$TMPDIR/imports") == __ZNK9IOService10isInactiveEv ]] || exit 1
 nm -gj /System/Library/Kernels/kernel > "$TMPDIR/exports"
 grep -Fx __ZNK9IOService10isInactiveEv "$TMPDIR/exports" >/dev/null || exit 1
fi
source media.sh
G=$TMPDIR/mock; mkdir -p "$G/vcnup"; now=120
sysctl(){ echo counters; }
xy_track_ring 'vcn 1 stuck 0 RPTR 0x10 WPTR 0x10'
xy_track_ring 'vcn 1 stuck 0 RPTR 0x10 WPTR 0x20'
[[ ${xy_dump:-0} == 0 ]]
xy_track_ring 'vcn 1 stuck 0 RPTR 0x10 WPTR 0x20'
[[ $xy_dump == 120 ]]
now=121;xy_track_ring 'vcn 1 stuck 1'; [[ $xy_dump == 120 ]]
now=185;xy_track_ring 'vcn 1 stuck 1'; [[ $xy_dump == 185 ]]
echo 'AX210 link policy, imports, CPU, board and media watchdog PASS'
sed -n '/^static unsigned powerEpoch;/,/^IOReturn setPowerState/{ /^IOReturn setPowerState/!p; }' "$out/panel/XingyaoPanelBridge.cpp" > "$TMPDIR/panel-path.inc"
clang++ -I"$TMPDIR" -std=c++17 -fsanitize=address,undefined test-panel.cpp -o "$TMPDIR/test-panel"
"$TMPDIR/test-panel"
clang++ -std=c++17 -fsanitize=address,undefined "$out/../R28/test-wake.cpp" -o "$TMPDIR/test-wake"
"$TMPDIR/test-wake"
source sleep.sh
mkdir -p "$G/ctl";lastmode=invalid
ready(){ return 0; }
setval(){ printf -v "$1" '%s' "$2"; }
for mode in board media safe;do
 for hint in shallow deep;do
  echo "$mode" > "$G/ctl/r20-sleep"; echo "$hint" > "$G/ctl/sleep-mode"; policy
  [[ $phx_pm_vcn_s0i3 == 0 ]] || exit 1
  case $hint:$mode in deep:board) expected=1:64:3;; deep:media) expected=1:0:3;; deep:safe) expected=1:0:0;; *) expected=0:0:0;; esac
  [[ $phxs0ix_oshint:$phxs0ix_d3hot:$phx_pm_dcn_s0i3 == "$expected" ]] || exit 1
 done
done
echo '6 sleep policies passed'
