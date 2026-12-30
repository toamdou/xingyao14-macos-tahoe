set -eu
source gpu.sh
readval(){ [[ $1 != phxfb1_hw ]] || { echo "$hwstate";return; };echo "${!1:-0}"; }
sysctl(){ shift;for x;do x=${x#debug.};printf -v "${x%%=*}" '%s' "${x#*=}";done; }
only_panel=1;src='Battery Power';race_policy;apply_race
[[ "$quiet $delay $phx_pm_race_burst_subs $phx_pm_race_burst_busy" = '1000 10 48 40' ]]
src='AC Power';race_policy;apply_race
[[ "$quiet $delay $phx_pm_race_burst_subs $phx_pm_race_burst_busy" = '1400 30 40 25' ]]
only_panel=0;src='Battery Power'
for hwstate in 1 2 16 32 256 512 unknown; do race_policy;[[ $quiet = 1400 ]];done
hwstate=0;race_policy;[[ $quiet = 1000 ]]
phx_pm_gfxoff_fast=unavailable;if apply_race;then exit 1;fi
echo 'GPU policy tests passed'
cap=race;race_policy;[[ $mhz = 1500 ]]
cap=race-max;race_policy;[[ $mhz = 0 && $threshold = 25 ]]
cap=race;src='AC Power';race_policy;[[ $mhz = 0 ]]
