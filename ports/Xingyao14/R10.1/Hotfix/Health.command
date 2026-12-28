#!/bin/bash
set -u
umask 077
G=/Users/Shared/gpu
out="$HOME/Desktop/XY-Health-$(date +%Y%m%d-%H%M%S).txt"
{
 cat "$G/daemon-state" "$G/xy-power.txt" "$G/xy-display.txt"
 ioreg -lw0 | grep -E '"(XYDDCReady|XYGammaFallback|XingyaoPanelBridgeEDID|XYState|XYVersion|XYHopCount|XYVoiceEligible)"|"(IODisplayEDID)" =' | sed -E 's/("IODisplayEDID" = ).*/\1present/'
 sysctl debug.phx_cppc_dump debug.phxs0ix_s0i3_total_us
 for ((i=0;i<=12;i++)); do
    date +%T
    sysctl debug.phx_pm_apu_mw debug.phx_pm_gfx_temp debug.phx_pm_soc_temp debug.phx_pm_throttler debug.phx_pm_gfxoff_state debug.nvaccel_iop_ok debug.phxfb_zerocopy debug.phxfb_zc_faults debug.phx_hang_kills 2>/dev/null
    (( i==12 )) || sleep 5
 done
} 2>&1 | tee "$out"
