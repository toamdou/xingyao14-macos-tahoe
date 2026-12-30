#!/bin/bash
set -euo pipefail
umask 077
G=/Users/Shared/gpu
B=/var/root/Xingyao-R49
job=system/local.xingyao.xywake
old=9ff19d24c1586a8ecc0ed2d5c9dd40ad207901c502a9e7e0acf427e669816a5c
hash(){ shasum -a256 "$1" | cut -d' ' -f1; }
readval(){ sysctl -n debug."$1"; }
setval(){ sysctl -w debug."$1=$2"; [[ $(readval "$1") == "$2" ]]; }
[[ $EUID == 0 && ! -L $G && ! -L $G/xywake && $(hash "$G/xywake") == "$old" && ! -e $G/xy47-domain-off && ! -L $G/xy47-domain-off ]]
[[ $(readval phx_pm_state) == 1 && $(readval phxfb_zerocopy) == 0 && $(readval phx_pm_dcn_s0i3) == 127 && $(readval phx_pm_vcn_s0i3) == 1 && ! -e /var/db/phxboot.pending ]]
launchctl print "$job" >/dev/null
mkdir -m700 "$B"
cp -p "$G/xywake" "$B/xywake"
[[ $(hash "$B/xywake") == "$old" ]]
install -m755 -o root -g wheel xywake "$B/new"
[[ $(hash "$B/new") == "$1" ]]
codesign --verify --strict "$B/new"
install -m644 /dev/null "$G/xy47-domain-off"
setval phx_pm_dcn_s0i3 3
setval phx_pm_vcn_s0i3 0
setval phxs0ix_hpetfix 0
rollback(){ install -m755 "$B/xywake" "$G/.wake49" && mv -f "$G/.wake49" "$G/xywake" && launchctl kickstart -k "$job"; }
install -m755 "$B/new" "$G/.wake49"
trap rollback ERR
mv -f "$G/.wake49" "$G/xywake"
launchctl kickstart -k "$job"
sleep 2
launchctl print "$job" | grep 'state = running'
if [[ $(hash "$G/xywake") != "$1" ]];then false;fi
trap - ERR
sysctl debug.phx_pm_dcn_s0i3 debug.phx_pm_vcn_s0i3 debug.xy41_pad debug.phxs0ix_d3hot debug.phxs0ix_oshint
