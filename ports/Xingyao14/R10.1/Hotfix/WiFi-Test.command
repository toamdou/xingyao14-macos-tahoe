#!/bin/bash
# Run after joining the normal AP. No driver replacement, SSID collection or DNS changes.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
umask 077
[[ $(uname -s) = Darwin && $EUID != 0 ]] || exit 1
iface=$(networksetup -listallhardwareports | awk '/Hardware Port: (Wi-Fi|AirPort)/{getline;print $2;exit}')
if [[ ! $iface =~ ^en[0-9]+$ ]]; then
 iface=$(/usr/bin/osascript -l JavaScript -e 'ObjC.import("CoreWLAN"); ObjC.unwrap($.CWWiFiClient.sharedWiFiClient.interface.interfaceName)' 2>/dev/null || :)
fi
[[ $iface =~ ^en[0-9]+$ ]] || { echo '未找到无线网卡'; exit 1; }
out="$HOME/Desktop/XY-WiFi-$(date +%Y%m%d-%H%M%S).txt"
echo '本次将通过 Wi-Fi 测试上下行，可能消耗大量流量。'
read -r -p '输入 YES 开始 ' answer
[[ $answer = YES ]] || exit 0
probe(){
 date
 ifconfig awdl0 2>/dev/null | head -1
 netstat -I "$iface" -bnd | head -2
 /usr/bin/osascript -l JavaScript <<'JXA' || echo "CoreWLAN unavailable"
ObjC.import('CoreWLAN')
var w=$.CWWiFiClient.sharedWiFiClient.interface
var r=Number(w.rssiValue),n=Number(w.noiseMeasurement)
var s='TX-Mbps='+w.transmitRate+' RSSI='+r+' noise='+n+' PHY='+w.activePHYMode
if(r<0 && n<r) s+=' SNR-dB='+(r-n)
try { s+=' channel='+w.wlanChannel.channelNumber }catch(e){}
s
JXA
}
{
 echo "$iface"
 kmutil showloaded 2>/dev/null | grep -i itlwm || :
 cat /Users/Shared/gpu/daemon-state 2>/dev/null || :
 probe
 gw=$(ipconfig getoption "$iface" router 2>/dev/null || :)
 if [[ $gw =~ ^[0-9.]+$ ]]; then
  echo 'Gateway ICMP'
  ping -b "$iface" -c 10 -W 1000 "$gw" 2>/dev/null | tail -2 || :
 fi
 echo 'Sequential downlink and uplink'
 /usr/bin/networkQuality -I "$iface" -s || echo 'networkQuality unavailable or failed'
 probe
} 2>&1 | tee "$out"
echo "$out"
