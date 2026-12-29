#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
G=/Users/Shared/gpu
val(){ sysctl -n "debug.$1"; }
setval(){ sysctl -w "debug.$1=$2" >/dev/null && [[ $(val "$1") == "$2" ]]; }
ready(){
 [[ -s /var/run/xy101.ready && ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && ! -e $G/phxboot-off && ! -e $G/vcnup/off && ! -e $G/r18-power-off ]] &&
 [[ $(cat /var/run/xy101.ready) == "$(pgrep -x WindowServer | head -1) $(sysctl -n kern.bootsessionuuid)" ]] &&
 [[ $(val phxs0ix_ready) == 1 && $(val phxs0ix_ec_ready) == 1 && $(val phxs0ix_gpe_mask) == 2048 && $(val phxs0ix_gpio_wake) == 1 && $(val phxs0ix_oshint) == 1 && $(val phxs0ix_cstate) == 2 && $(val phx_deep_idle_resume) == 1 && $(val phx_pm_state) == 1 && $(val phxvcn) == 1 && $(val phxmmvm) == 1 && $(val phx_hang_kills) == 0 && $(val nvaccel_iop_fail) == 0 ]]
}
for i in {1..90}; do ready && break;sleep 4;done
ready || exit 1
loaded=$(kmutil showloaded 2>/dev/null)
for id in 7E490B0E-4D6C-35C9-9A13-DA950F0022E4 A5CDB962-978A-3C2E-AE39-0F8E741369BF;do grep -qi "$id" <<< "$loaded" || exit 1;done
[[ $(val phxs0ix_d3hot) == 0 && $(val phx_pm_dcn_s0i3) == 0 && $(val phx_pm_vcn_s0i3) == 0 ]] || exit 1
reset_power(){ setval phxs0ix_d3hot 0 || :;setval phx_pm_dcn_s0i3 0 || :;setval phx_pm_vcn_s0i3 0 || :; }
trap reset_power EXIT
trap 'exit 0' TERM INT HUP
# Only AX210/GPP6, HUBP blank + display idle. Preserve panel clocks, OTG, EC and RTC.
setval phx_pm_dcn_s0i3 3
setval phx_pm_vcn_s0i3 1
setval phxs0ix_d3hot 64
prev=$(val phxs0ix_sleeps)
if grep -qi EB116903-E304-346F-A370-02EAB941E03B <<< "$loaded" && [[ ! -e "$G/r18-gamma-tested" ]];then
    if "$G/xy-gamma" test > "$G/r18-gamma.log" 2>&1;then touch "$G/r18-gamma-tested";fi
fi
while [[ ! -e $G/r18-power-off ]]; do
 sleep 10
 cur=$(val phxs0ix_sleeps)
 if [[ $cur != "$prev" ]]; then
  prev=$cur
  for j in {1..20};do ready && break; sleep 3;done
  sysctl debug.phxs0ix_sleeps debug.phxs0ix_s0i3_total_us debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3_rc debug.phxvcn debug.phxmmvm debug.phxfb_zc_faults debug.phx_hang_kills debug.nvaccel_iop_fail > "$G/r18-wake.txt"
  if ! ready || [[ $(val phxfb_zc_faults) != 0 ]];then touch "$G/r18-power-off";exit 1;fi
 fi
done
