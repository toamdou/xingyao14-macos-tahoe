#!/bin/bash
set -eu
cd "$(dirname "$0")"
code=$(sed -n '/^    if \[\[ \$frames = /,/^    prev_frames=/p' zcperm.sh)
[[ -n $code ]]
say(){ reason=$1; }
val(){ echo "gfx(r=1 pend=$pend wptr=150 done=$doneptr f=102 old=99/v8) cmp(r=1 pend=0 f=0)"; }
for test in busy static stuck progress; do
 pending='';blocked=0;frames=0;prev_frames=0;reason='';doneptr=99;pend=1
 for i in {1..24};do
  case $test in busy) doneptr=$i;;static) pend=0;;progress) frames=$i;;esac
  eval "$code"
 done
 if [[ $test == stuck ]];then [[ $reason == 'frame stall with unchanged pending graphics fence' && $i == 13 ]];else [[ -z $reason ]];fi
 echo "PASS $test"
done
