"""Read-only postboot report. No sleep requests, register writes or assertions."""
from pathlib import Path as P
import subprocess as sp,plistlib
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R51'
def read(*cmd):return sp.check_output(cmd,text=True).strip()
def nodes(c):return plistlib.loads(sp.check_output(['ioreg','-arc',c,'-d1']))
sp.run(['python3','-IB',d/'install51.py','verify'],check=True)
loaded=read('kmutil','showloaded').upper();active=True
for k in (d/'idle/build/PhxS0ix.kext',d/'usb/build/PhoenixLab/OpenUSB4.kext',r/'R48/bringup/build/PhxBringup.kext',r/'R48/payload/XY74Panel.kext'):
 uid=read('dwarfdump','--uuid',next((k/'Contents/MacOS').iterdir())).split()[1]
 print(k.name,uid,'loaded' if uid in loaded else 'pending');active &= uid in loaded
for c in ('PhxS0ix','OpenUSB4','PhxAMDFB'):
 for node in nodes(c):print(c,{k:v for k,v in node.items() if k.startswith(('XY51','XY42','XY48Panel','AMDControllerFunction','AMDState','XingyaoWakeDPCD','XingyaoOLEDBlanked'))})
for k in 'phxs0ix_sleeps xy41_time xy32_pep_stage xy24_entered xy24_exited phxs0ix_blockers phxs0ix_rtc_blocked phxs0ix_no_rtc_wake phxs0ix_oshint phx_pm_dcn_s0i3 phx_pm_vcn_s0i3 phx_wake_fence_ok phx_deep_idle_wakes phx_hang_kills nvaccel_iop_fail phxfb_bl_dark phxfb_zerocopy phxfb_zc_faults phxvcn phxmmvm'.split():print(k,read('sysctl','-n','debug.'+k))
if active:
 sp.run(['python3','-IB',r/'R42/firmware.py','live'],check=True)
 print('R51 loaded. Check SMU/FCH and physical panel separately.')
else:print('R51 staged. Current sleep counters belong to the previous drivers.')
