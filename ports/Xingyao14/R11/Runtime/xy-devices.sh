#!/bin/bash
# IOService matching is not proof of a successful tunnel or functional input.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
umask 077
G=/Users/Shared/gpu
tmp=$(mktemp "$G/.devices.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT
{
    date -u
    sw_vers
    echo 'Loaded drivers'
    kmutil showloaded 2>/dev/null | grep -Ei 'Phx|xy6|Voodoo|USB4|Thunderbolt|Bluetooth|itlwm|AppleHDA|NVMeFix|AppleMultitouch|Xingyao' || :
    echo 'Service names only. A controller does not prove tunnelling.'
    ioreg -p IOService -w0 | grep -Ei 'NHI[01]|USB4|Thunderbolt|XHC[0134]|BLTP|TPDD|Voodoo|Multitouch|HDEF|Phx|IOAccelerator|AppleDisplay|IOAudioEngine' || :
    echo 'Display, audio and Thunderbolt summary'
    system_profiler -detailLevel mini SPDisplaysDataType SPAudioDataType SPThunderboltDataType 2>/dev/null | grep -Ei 'Metal|780M|Resolution|Hz|Default Input|Default Output|Channels|Transport|Thunderbolt|USB4|Link Status|Speed|No device' || :
    sysctl debug.phx_cppc_supported debug.phxfb_zerocopy debug.phxfb_zc_faults debug.phxs0ix_s0i3_total_us || :
} > "$tmp" 2>&1
chmod 644 "$tmp"
mv -f "$tmp" "$G/xy-devices.txt"
