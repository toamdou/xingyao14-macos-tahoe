"""On-demand SDC4203 inspection. Never request wake or change link state."""
import subprocess as sp,sys,re,plistlib
from pathlib import Path as P
def read(*args):return sp.check_output(args,text=True,stderr=sp.DEVNULL).strip()
def val(key):return read('/usr/sbin/sysctl','-n','debug.'+key)
def fields(s):return {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)\b',s)}
def live():
 rows=plistlib.loads(sp.check_output(['/usr/sbin/ioreg','-arc','PhxAMDFB','-d1']))
 r,=[v for v in rows if v.get('XingyaoAUXBrightnessActive') and v.get('XingyaoPanelLinkLaneCount')==4]
 return r
def link(v):
 if v is None:return 'no wake sample'
 if v<0 or v>0xffffff:return 'AUX unavailable'
 return 'aligned' if v&0x17777==0x17777 else 'incomplete'
def awake():
 if any(P(x).exists() for x in ('/var/db/phxboot.pending','/var/db/vcnboot.pending','/Users/Shared/gpu/phxboot-off')):return False
 if [val(k) for k in ('phxfb_bl_dark','phx_pm_state','phx_hang_kills','nvaccel_iop_fail','phxfb_zc_faults')]!=['0','1','0','0','0']:return False
 return live().get('XingyaoOLEDBlanked') is False and 'state=4 ' in read(P(__file__).resolve().parents[4]/'R28/tmp/probe')
def main():
 for v,expected in [(None,'no wake sample'),(0xffffffff,'AUX unavailable'),(0x17777,'aligned'),(0x7777,'incomplete'),(0x17773,'incomplete')]:assert link(v)==expected
 r=live();print('wake DPCD',link(r.get('XingyaoWakeDPCD')),'blank',r.get('XingyaoOLEDBlanked'),'DSC',r.get('XingyaoPanelDSCEnabled'))
 print('deflash',[(k,val('phxfb_deflash_'+k)) for k in ('ok','tmo','autoresume','flip_ms','last_ms')])
 if not awake():print('No active scanout probe while guarded');return
 timing=fields(val('xingyao_scanout'));print('OTG',timing)
 if not awake():return
 aux=fields(val('xingyao_oled'));print('AUX',aux)
 if timing.get('htotal')!=3080 or not 46000<=timing.get('millihz',0)<=123000:raise RuntimeError('unexpected OTG measurement')
 if not aux.get('sink_read') or not aux.get('source_enabled') or aux.get('blanked') or aux.get('source_mnits')!=aux.get('requested_mnits'):raise RuntimeError('AUX readback mismatch')
 print('Timing and luminance confirmed. Pixel content unverified.')
if __name__=='__main__':main()
