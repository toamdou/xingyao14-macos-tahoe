set -eu
cd "$(dirname "$0")"
. ./fence.sh
prev_frames=5;pending='';blocked=0
sample(){ xy_fence_sample "gfx(r=1 pend=$1 wptr=50 done=28 f=$2 old=$3/v8) cmp(r=1 pend=0 f=0)" "${4:-5}" "${5:-0}"; }
for pair in '0 10 0' '1 728926 728926' '2 729204 729203' '1 100 99' '1 18446744073709551615 18446744073709551614';do
 for ((i=0;i<18;i++));do sample $pair;[[ $blocked == 0 && -z $pending ]];done
done
for pair in '1 9 10' '1 729072 729073' '1 18446744073709551614 18446744073709551615';do
 for ((i=0;i<=12;i++));do sample $pair;[[ $blocked == "$i" ]];done
 sample 1 5 8 5 1;[[ $blocked == 0 && -z $pending ]]
done
sample 1 12 14;sample 1 12 14;[[ $blocked == 1 ]];sample 1 13 14;[[ $blocked == 0 ]]
sample 1 13 14 6;[[ -z $pending ]]
if xy_fence_sample 'bad ring' 5 0 || xy_fence_sample '' 5 '?';then exit 1;fi
printf 'PASS completed, pending, idle, dark, progress, malformed and 64-bit samples\n'
