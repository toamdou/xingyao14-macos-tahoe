#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
val(){ sysctl -n "debug.$1"; }
setval(){ sysctl -w "debug.$1=$2" >/dev/null && [[ $(val "$1") == "$2" ]]; }
ready(){
 [[ -s /var/run/xy101.ready && ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && ! -e $G/phxboot-off && ! -e $G/r18-power-off ]] &&
 [[ $(cat /var/run/xy101.ready) == "$(pgrep -x WindowServer | head -1) $(sysctl -n kern.bootsessionuuid)" ]] &&
 [[ $(val phxs0ix_ready) == 1 && $(val phxs0ix_ec_ready) == 1 && $(val phxs0ix_gpe_mask) == 2048 && $(val phxs0ix_gpio_wake) == 1 && $(val phxs0ix_oshint) == 1 && $(val phxs0ix_cstate) == 2 && $(val phx_deep_idle_resume) == 1 && $(val phx_pm_state) == 1 && $(val phx_hang_kills) == 0 && $(val nvaccel_iop_fail) == 0 ]]
}
for i in {1..90}; do ready && break;sleep 4;done
ready || exit 1
loaded=$(kmutil showloaded 2>/dev/null)
grep -Ei "org[.]wujie14[.]PhxS0ix .*(7E490B0E-4D6C-35C9-9A13-DA950F0022E4|CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36) " <<< "$loaded" >/dev/null || exit 1
for id in E8BF8B59-7582-4F4D-80B5-F98707239585 EB116903-E304-346F-A370-02EAB941E03B A5CDB962-978A-3C2E-AE39-0F8E741369BF;do grep -qi "$id" <<< "$loaded" || exit 1;done
[[ $(val phxs0ix_d3hot) == 0 && $(val phx_pm_dcn_s0i3) == 0 && $(val phx_pm_vcn_s0i3) == 0 ]] || exit 1
reset_power(){ setval phxs0ix_d3hot 0 || :;setval phx_pm_dcn_s0i3 0 || :;setval phx_pm_vcn_s0i3 0 || :; }
trap reset_power EXIT
trap 'exit 0' TERM INT HUP
policy(){
 local mode=board
 if [[ -f $G/ctl/r20-sleep && ! -L $G/ctl/r20-sleep ]];then read -r mode < "$G/ctl/r20-sleep" || mode=safe;fi
 case $mode in
  board) dcn=3; vcn=0; d3=64;;
  media) dcn=3; vcn=0; d3=0;;
  *) dcn=0; vcn=0; d3=0;;
 esac
 if [[ $mode != "$lastmode" ]];then
  ready || exit 1
  setval phxs0ix_d3hot 0
  setval phx_pm_dcn_s0i3 "$dcn"
  setval phx_pm_vcn_s0i3 "$vcn"
  setval phxs0ix_d3hot "$d3"
  lastmode=$mode
 fi
}
lastmode=invalid
policy
prev=$(val phxs0ix_sleeps)
if grep -qi EB116903-E304-346F-A370-02EAB941E03B <<< "$loaded" && [[ ! -e "$G/r18-gamma-tested" ]];then
    if "$G/xy-gamma" test > "$G/r18-gamma.log" 2>&1;then touch "$G/r18-gamma-tested";fi
fi
sample(){
 date '+%FT%T%z'
 pmset -g batt | awk '/InternalBattery/{print $3,$4}'
 sysctl debug.phxs0ix_clpc debug.phxs0ix_choose_cpu debug.phxs0ix_idle_stat debug.phx_pm_race_idle_cap debug.phx_pm_gfxoff_delay_ms debug.phxfb_zerocopy debug.phxfb_zc_faults debug.phxs0ix_blockers debug.phxs0ix_pm1_sts_wake debug.phxs0ix_gpe0_sts_wake
}
sample > "$G/r20-start.txt"
tick=0
while [[ ! -e $G/r18-power-off ]]; do
 sleep 10
 cur=$(val phxs0ix_sleeps)
 if [[ $cur != "$prev" ]]; then
  prev=$cur
  sleep 12
  for j in {1..20};do ready && break; sleep 3;done
  sysctl debug.phxs0ix_s0i3_last_us debug.phx_wake_flags debug.phx_wake_stage debug.phx_wake_fence_ok debug.phxfb_drr_stat debug.phxfb_zc_flips debug.phxs0ix_sleeps debug.phxs0ix_s0i3_total_us debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3_rc debug.phxvcn debug.phxmmvm debug.phxfb_zc_faults debug.phx_hang_kills debug.nvaccel_iop_fail > "$G/r18-wake.txt"
  { cat "$G/r20-last.txt" 2>/dev/null || :; sample; date '+%FT%T%z'; cat "$G/r18-wake.txt"; pmset -g batt | awk '/InternalBattery/{print $3,$4}'; } >> "$G/r20-wakes.log"
  if [[ $(wc -c < "$G/r20-wakes.log") -gt 262144 ]];then mv -f "$G/r20-wakes.log" "$G/r20-wakes.previous"; fi
  lastmode=invalid
  if ! ready || [[ $(val phxfb_zc_faults) != 0 ]];then touch "$G/r18-power-off";exit 1;fi
 fi
 if [[ -e /var/db/vcnboot.pending ]];then continue;fi
 policy
 if ((tick%6==0));then sample > "$G/r20-last.txt";fi
 tick=$((tick+1))
done
