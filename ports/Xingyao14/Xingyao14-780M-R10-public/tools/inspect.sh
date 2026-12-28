#!/bin/bash
# Read-only. Output is intended for local review, not public upload.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ $(uname -s) = Darwin ]] || exit 1
echo "Local diagnostics. Review device names before sharing."
date
sw_vers
for c in PhxAMDFB IODisplayConnect AppleDisplay AppleBacklightDisplay; do
  echo "$c"
  ioreg -r -c "$c" -l -w0 -d1 | grep -E 'class |"(IOFBDependentIndex|PhxFBWidth|PhxFBHeight|PhxFBRefreshMilliHz|DisplayVendorID|DisplayProductID|DisplayProductName|XingyaoAUXBrightnessActive|XingyaoNative120Active|XingyaoAUXBrightnessWriteOK)"|IODisplayEDID' | sed -E 's/("IODisplayEDID" = ).*/\1[present]/'
done
system_profiler -detailLevel mini SPDisplaysDataType SPAudioDataType SPThunderboltDataType | grep -Ei '^[ ]+[^:]+:$|Resolution:|UI Looks like:|Main Display:|Metal Support:|Channels:|Transport:|No hardware|Speed:'
ioreg -p IOService -w0 | grep -Ei 'NHI[01]@|AppleUSBXHCIPCI|ThunderboltNHI|IOThunderboltController|VoodooHDADevice|IOAudioEngine '
echo "60 second sample. Keep the workload constant."
for ((i=0;i<12;i++)); do
  date '+%T'
  pmset -g batt | head -1
  sysctl debug.phx_pm_apu_mw debug.phx_pm_gfx_temp debug.phx_pm_soc_temp debug.phx_pm_gfxoff_state debug.phx_pm_gfx_allows debug.phx_pm_throttler debug.phxfb_zerocopy debug.nvaccel_iop_ok debug.phx_hang_kills debug.phxs0ix_idle_stat debug.phxs0ix_s0i3_total_us 2>/dev/null
  ps -A -o %cpu=,comm= | awk '/WindowServer$|hdmid.sh$|phxcppcd.sh$/{n=split($NF,s,"/");print s[n],$1}'
  sleep 5
done
