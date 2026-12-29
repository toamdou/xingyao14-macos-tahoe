#!/usr/bin/python3 -B
import subprocess as s,time,statistics as st,plistlib,re,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
keys='phx_pm_socket_mw_avg phx_pm_soc_temp phx_pm_race_idle_cap phx_pm_gfxoff_delay_ms phxs0ix_clpc phxs0ix_choose_cpu phxs0ix_sleeps phxs0ix_s0i3_total_us phxs0ix_d3hot_count phxfb_zc_faults phx_hang_kills nvaccel_iop_fail'.split()
def read(*args):return s.check_output(args)
def sample():
 a=plistlib.loads(read('ioreg','-arc','AppleSmartBattery'))[0]
 d=dict(zip(keys,map(int,read('sysctl','-n',*['debug.'+k for k in keys]).splitlines())))
 d.update(time=time.time(),ac=a.get('ExternalConnected'),pct=a.get('CurrentCapacity'),hz=int(re.search(rb'eff_mhz=(\d+)',read('sysctl','-n','debug.phxfb_drr_stat'))[1])/1000)
 ma=a.get('Amperage');mv=a.get('Voltage')
 if ma and ma>=2**63:ma-=2**64
 if d['ac'] is False and ma and -20000<ma<0 and mv:d['battery_W']=-ma*mv/1e6
 return d
rows=[]
for i in range(int(sys.argv[1]) if len(sys.argv)>1 else 30):
 if i:time.sleep(2)
 rows.append(sample())
for ac in (True,False):
 for hz in sorted(set(r['hz'] for r in rows)):
  group=[r for r in rows if r['ac']==ac and r['hz']==hz]
  if group:
   print('AC' if ac else 'DC',hz,'Hz',len(group),'samples, median socket W',st.median(r['phx_pm_socket_mw_avg'] for r in group)/1000,'SoC C',st.median(r['phx_pm_soc_temp'] for r in group)/100)
   watts=[r['battery_W'] for r in group if 'battery_W' in r]
   if watts:print('median discharge W',st.median(watts))
(root/'power-latest.json').write_text(json.dumps(rows,indent=2))
