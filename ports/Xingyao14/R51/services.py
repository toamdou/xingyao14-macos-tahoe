from pathlib import Path as P
import subprocess as sp,hashlib
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R51';g=P('/Users/Shared/gpu')
def uid(p):return sp.check_output(['dwarfdump','--uuid',next((d/p/'Contents/MacOS').iterdir())],text=True).split()[1]
def output(n,a):
 p=d/n;p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
idle=uid('idle/build/PhxS0ix.kext');usb=uid('usb/build/PhoenixLab/OpenUSB4.kext')
a=(r/'R48/r18-power.sh').read_text().replace('13019827-C7AF-3A23-A829-A88FE98112A0',idle).replace('for id in BE4',f'for id in {usb} BE4')
a=a.replace('reset_power(){','reset_power(){ setval phxs0ix_no_rtc_wake 0 || :; setval phxs0ix_gpe_only 0 || :;').replace('! -e $G/xy47-domain-off','! -e $G/xy51-domain-off && ! -e /var/db/xy51-display.pending && ! -e $G/xy48-off').replace('|| dcn=3','|| { dcn=3;vcn=0; }')
a=a.replace('  setval phx_pm_vcn_s0i3 "$vcn"','''  if [[ $dcn == 127 ]];then
   setval phxs0ix_pwrbtn 0
   setval phxs0ix_no_rtc_wake 2
   setval phxs0ix_gpe_only 1
  else
   setval phxs0ix_no_rtc_wake 0
   setval phxs0ix_gpe_only 0
  fi
  setval phx_pm_vcn_s0i3 "$vcn"''').replace(' if [[ -e /var/db/vcnboot.pending ]];then continue;fi',' if [[ -e /var/db/vcnboot.pending || -e /var/run/xy51-display ]];then continue;fi')
a=a.replace('  sysctl debug.xy47_key','  sysctl debug.phxs0ix_rtc_blocked debug.phx_pm_dcn_s0i3 debug.phx_pm_vcn_s0i3 debug.xy47_key')
output('r18-power.sh',a)
a=(g/'vcnup/vcnwake.sh').read_text();a=a.replace('from=1; [ "$v" != "0xffffffff" ] && from=2','''case "$v" in
  0xffffffff) from=1 ;;
  0x00000101|0x00000105) from=3 ;;
  *) echo "VCN: unexpected UVD_POWER_STATUS $v";exit 1 ;;
esac''').replace('sysctl debug.phxmmvm=0 >/dev/null 2>&1','sysctl -w debug.phxmmvm=0 >/dev/null || exit 1').replace('sysctl debug.phxvcn=1','sysctl -w debug.phxvcn=1')
output('vcnwake.sh',a)
a=(g/'xy-media.sh').read_text();a=a.replace('healthy || exit 0','''healthy || exit 0
# Only rearm the recorded R48 ring timeout on a different boot, after the boot guard.
rearm=/var/db/xy51-media-once
if [[ -f $rearm && ! -L $rearm && -f $D/off && ! -L $D/off && ! -s $D/off && ! -e /var/db/vcnboot.pending && $(cat "$G/ctl/vcn") == full ]];then
 read -r boot stamp < "$rearm"
 if [[ -n $boot && $(sysctl -n kern.bootsessionuuid) != "$boot" && $(stat -f '%i-%m' "$D/off") == "$stamp" && $(shasum -a256 "$D/wake.log" | cut -d' ' -f1) == c3fa41dd404ed1615466af9f6a6a3d8e6cfafd3052b2f8c49f2f6041cf79449c ]];then
   mv "$rearm" /var/root/Xingyao-R51/rearm-used && mv "$D/off" /var/root/Xingyao-R51/vcn-off || exit 1
 fi
fi''',1)
a=a.replace('    cur=$(readval phxs0ix_sleeps)','''    [[ ! -e /var/run/xy51-display && $(readval phxfb_bl_dark) == 0 && $(readval phx_pm_ms) -gt 0 ]] || continue
    cur=$(readval phxs0ix_sleeps)''').replace('    prev=$cur\n    sleep 4','''    sleep 4
    [[ ! -e /var/run/xy51-display && $(readval phxfb_bl_dark) == 0 && $(readval phx_pm_ms) -gt 0 ]] || continue
    prev=$cur''')
output('xy-media.sh',a)
