"""Read-only DPM validation. Compare two samples across the Metal suite."""
import subprocess as sp
keys='state mode dpm_min dpm_max hardmin softmax gfx_max gfxclk race_idle_cap race_boosts race_drops updates errors'.split()
def sample():
 values=sp.check_output(['sysctl','-n',*['debug.phx_pm_'+k for k in keys]],text=True).split()
 if len(values)!=len(keys):raise RuntimeError('incomplete PM sample')
 return dict(zip(keys,map(int,values)))
def report(a,b):
 print('DPM',a,b,flush=True)
 for row in (a,b):
  lo,hi=row['dpm_min'],row['dpm_max']
  if row['state']!=1 or not 100<=lo<hi<=4000:return 'UNAVAILABLE firmware range'
  if row['mode'] and not lo<=row['hardmin']<=row['softmax']<=min(hi,max(lo,row['gfx_max'] or hi)):return 'UNCONFIRMED driver limits'
 if b['errors']!=a['errors'] or b['updates']<=a['updates']:return 'UNCONFIRMED metrics'
 if a['mode']!=3 or b['mode']!=3:return 'Mode 3 not continuously requested at sample points'
 if any(a[k]!=b[k] for k in ('gfx_max','race_idle_cap','dpm_min','dpm_max')):return 'Policy changed during measurement'
 if all(b[k]>a[k] for k in ('race_boosts','race_drops')):return 'Driver boost and drop observed'
 return 'Limits sent, boost/drop pair unconfirmed'
if __name__=='__main__':
 import time
 a=sample();time.sleep(1);print(report(a,sample()))
