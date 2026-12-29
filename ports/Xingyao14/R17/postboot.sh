#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp
kmutil showloaded 2>/dev/null | grep -i 'PhxS0ix .*7E490B0E-4D6C-35C9-9A13-DA950F0022E4'
for k in phxs0ix_sleeps phxs0ix_s0i3_total_us phxs0ix_vga_pmcsr phxs0ix_d3hot phxs0ix_gpe_mask phxs0ix_gpio_wake phxs0ix_oshint phxs0ix_blockers phxs0ix_choose_pack phxs0ix_choose_bg_smt phxs0ix_clpc_down_hold_us phx_pm_gfxoff_delay_ms phx_pm_dcn_s0i3 phx_pm_vcn_s0i3 phx_wake_stage phxfb_gamma_stat phxfb_drr_stat phxfb_zc_faults phxvcn_stat phx_hang_kills nvaccel_iop_fail;do sysctl debug.$k;done
[[ $(sysctl -n debug.phx_hang_kills) == 0 && $(sysctl -n debug.nvaccel_iop_fail) == 0 && ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending ]]
../R16/host/test_v67_metal32_metalfx --system
./encode4k av1
