#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
rc=0
bash package/Manage.command verify || rc=1
sysctl debug.phxs0ix_clpc_stat debug.phxs0ix_idle_stat debug.phxs0ix_blockers debug.phxs0ix_sleeps debug.phxs0ix_s0i3_last_us debug.phxs0ix_s0i3_total_us debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3_rc debug.phx_wake_stage debug.phx_wake_fence_ok debug.phxfb_drr_stat debug.phxfb_zc_faults debug.phxfb_zc_flips debug.phx_pm_socket_mw_avg debug.phx_pm_soc_temp || rc=1
for k in phx_hang_kills nvaccel_iop_fail phxfb_zc_faults;do [[ $(sysctl -n debug.$k) == 0 ]] || rc=1;done
pmset -g batt | awk '/Power|InternalBattery/{gsub(/\(id=[0-9]+\)/,"");print}'
if [[ -r /Users/Shared/gpu/r20-wakes.log ]];then tail -33 /Users/Shared/gpu/r20-wakes.log;fi
exit "$rc"
