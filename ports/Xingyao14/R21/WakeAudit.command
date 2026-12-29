#!/bin/bash
set -eu
pmset -g custom | grep -E 'Power:|^ +sleep |^ +displaysleep '
pmset -g log | grep -E 'Entering Sleep|Wake from|Display is turned' | tail -10
sysctl debug.phxs0ix_sleeps debug.phxs0ix_last_ms debug.phxs0ix_s0i3_last_us debug.phxs0ix_s0i3_total_us debug.phxs0ix_blockers debug.phxs0ix_acpi_found debug.phxs0ix_gpe0_sts_wake debug.phxs0ix_d3hot debug.phxs0ix_d3hot_count debug.phx_pm_dcn_s0i3 debug.phx_pm_vcn_s0i3 debug.phxvcn debug.phxmmvm debug.phxfb_zerocopy debug.phxfb_zc_faults debug.phx_hang_kills debug.nvaccel_iop_fail
for f in vcnup/off zcperm-disable r18-power-off;do if [[ -e /Users/Shared/gpu/$f ]];then echo "保护标记 $f";fi;done
