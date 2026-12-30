#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
val(){ sysctl -n "debug.$1"; }
setval(){ sysctl -w "debug.$1=$2" >/dev/null && [[ $(val "$1") == "$2" ]]; }
ready(){
 [[ -s /var/run/xy101.ready && ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && ! -e $G/phxboot-off && ! -e $G/r18-power-off ]] &&
 [[ $(cat /var/run/xy101.ready) == "$(pgrep -x WindowServer | head -1) $(sysctl -n kern.bootsessionuuid)" ]] &&
 [[ $(val phxs0ix_ready) == 1 && $(val phxs0ix_ec_ready) == 1 && $(val phxs0ix_gpe_mask) == 2048 && $(val phxs0ix_gpio_wake) == 1 && $(val phxs0ix_oshint) =~ ^[01]$ && $(val phxs0ix_cstate) == 2 && $(val phx_deep_idle_resume) == 1 && $(val phx_pm_state) == 1 && $(val phx_hang_kills) == 0 && $(val nvaccel_iop_fail) == 0 ]]
}
for i in {1..90}; do ready && break;sleep 4;done
ready || exit 1
loaded=$(kmutil showloaded 2>/dev/null)
grep -Ei "org[.]wujie14[.]PhxS0ix .*(13019827-C7AF-3A23-A829-A88FE98112A0) " <<< "$loaded" >/dev/null || exit 1
for id in BE4A7F5D-EE7C-3B3C-908C-A51578267D7A 6E422A6A-453C-32FE-9F42-2FFD91CDA46A C6D95BFA-799D-39DD-B3D9-8390B7E27F2E;do grep -qi "$id" <<< "$loaded" || exit 1;done
[[ $(val phxs0ix_d3hot) == 0 && $(val phx_pm_dcn_s0i3) == 0 && $(val phx_pm_vcn_s0i3) == 0 ]] || exit 1
reset_power(){ setval phxs0ix_hpetfix 0 || :; setval xy41_pad 0 || :; setval phxs0ix_d3hot 0 || :;setval phx_pm_dcn_s0i3 0 || :;setval phx_pm_vcn_s0i3 0 || :; }
trap reset_power EXIT
trap 'exit 0' TERM INT HUP
pad_ready(){
 [[ ! -e "$G/xy41-pad-off" ]] || return 1
 local nub
 nub=$(ioreg -r -c VoodooI2CDeviceNub -d1 -l -w0) || return 1
 [[ $(grep -c 'class VoodooI2CDeviceNub' <<<"$nub") == 1 ]] &&
 grep -q 'TPDD  <class VoodooI2CDeviceNub' <<<"$nub" &&
 grep -q '"IOName" = "BLTP7853"$' <<<"$nub" && grep -q '"Interrupt Mode" = "GPIO"$' <<<"$nub" &&
 grep -q '"gpioPin" = 8$' <<<"$nub" && grep -q '"gpioIRQ" = 8$' <<<"$nub" && grep -q '"i2cAddress" = 44$' <<<"$nub"
}
policy(){
 local mode=board sleepmode=deep hint=1
 if [[ -f $G/ctl/r20-sleep && ! -L $G/ctl/r20-sleep ]];then read -r mode < "$G/ctl/r20-sleep" || mode=safe;fi
 if [[ -f $G/ctl/sleep-mode && ! -L $G/ctl/sleep-mode ]];then read -r sleepmode < "$G/ctl/sleep-mode" || sleepmode=shallow;fi
 case $mode in
  board) dcn=127; vcn=1; d3=64;;
  media) dcn=3; vcn=0; d3=0;;
  *) dcn=0; vcn=0; d3=0;;
 esac
 if [[ $sleepmode != deep ]];then hint=0;d3=0;dcn=0;vcn=0;fi
 if [[ $mode:$sleepmode != "$lastmode" ]];then
  ready || exit 1
  setval phxs0ix_d3hot 0
  setval phx_pm_dcn_s0i3 0
  setval phx_pm_vcn_s0i3 0
  setval phxs0ix_oshint "$hint"
  if [[ $dcn == 127 ]];then
   ioreg -rc PhxAMDFB -d1 -w0 | grep -q '"XY48Panel" = Yes' || dcn=3
   [[ $(val phxfb_zerocopy) == 0 && -f $G/zcperm-disable && -f $G/zerocopy-off && ! -e $G/xy47-domain-off ]] || { dcn=3;vcn=0; }
   for port in hdmi dp dp2;do if [[ -e $G/hdmi/xy-$port-verified ]];then dcn=3;vcn=0;fi;done
  fi
  if [[ $dcn == 127 ]];then setval phxs0ix_hpetfix 1;else setval phxs0ix_hpetfix 0;fi
  setval phx_pm_vcn_s0i3 "$vcn"
  setval phx_pm_dcn_s0i3 "$dcn"
  setval phxs0ix_d3hot "$d3"
  if [[ $hint == 1 ]] && pad_ready;then setval xy41_pad 1;else setval xy41_pad 0;fi
  lastmode=$mode:$sleepmode
 fi
}
lastmode=invalid
policy
prev=$(val phxs0ix_sleeps)
if grep -qi 6E422A6A-453C-32FE-9F42-2FFD91CDA46A <<< "$loaded" && [[ ! -e "$G/r18-gamma-tested" ]];then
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
  sysctl debug.xy47_key debug.xy47_lamp debug.xy47_dptc debug.xy47_target debug.xy41_pad debug.xy41_time debug.phxs0ix_ioapic_wake debug.phxs0ix_gpio_diag debug.phxs0ix_pmc_idlemask_q debug.phxs0ix_pmc_idlemask_act debug.phxs0ix_pmc_oshint_err debug.phxs0ix_pci_d0 debug.xy32_pep_stage debug.xy24_entered debug.xy24_exited debug.xy24_usb debug.phxs0ix_s0i3_last_us debug.phx_wake_flags debug.phx_wake_stage debug.phx_wake_fence_ok debug.phxfb_drr_stat debug.phxfb_zc_flips debug.phxs0ix_sleeps debug.phxs0ix_s0i3_total_us debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3_rc debug.phxvcn debug.phxmmvm debug.phxfb_zc_faults debug.phx_hang_kills debug.nvaccel_iop_fail > "$G/r18-wake.txt"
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
