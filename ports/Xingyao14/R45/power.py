"""Bounded aggregate sample. No audio content, process arguments or user identifiers."""
import ctypes,plistlib,subprocess as sp,time,json
from pathlib import Path

def read(*args):return sp.check_output(args,text=True,timeout=5)
keys='phxfb_bl_dark phx_pm_apu_mw phx_pm_core_mw_avg phx_pm_soc_mw phx_pm_busy phx_pm_gfxclk phx_pm_gfxoff_state nvaccel_iop_ok phxfb_zerocopy phxfb_zc_flips phxfb_zc_hits phxfb_zc_misses phxfb_zc_faults nvaccel_iop_fail phx_hang_kills'.split()
def sample():
 b=plistlib.loads(sp.check_output(['ioreg','-arc','AppleSmartBattery','-d1'],timeout=5))[0]
 d=dict(zip(keys,map(int,read('sysctl','-n',*['debug.'+k for k in keys]).split())))
 d['external']=bool(b['ExternalConnected']);d['battery_out_W']=round(-ctypes.c_int64(b['InstantAmperage']).value*b['Voltage']/1e6,2)
 d['hal_sleep_block']=any('PreventUserIdleSystemSleep' in line and 'local.xingyao.hal-speaker.agg' in line for line in read('pmset','-g','assertions').splitlines())
 for line in read('ps','-A','-o','%cpu=,comm=').splitlines():
  cpu,proc=line.split(None,1)
  for key,suffix in [('sharing','/Screen Sharing'),('audio','Core Audio Driver (XingyaoAudio.driver)'),('ws','/WindowServer')]:
   if proc.endswith(suffix):d[key]=round(d.get(key,0)+float(cpu),1)
 return d
if __name__=='__main__':
 for i in range(4):
  if i:time.sleep(4)
  print(json.dumps(sample()),flush=True)
