"""Read the live scheduler, using the same H255 capabilities as the kernel."""
from pathlib import Path as P
import re,subprocess as sp,sys

def verify(s,expected):
 cpus=re.findall(r'\b(\d+):[A-Z]/\d+/\d+\((\d+)\)',s)
 if [int(n) for n,_ in cpus]!=list(range(16)):raise RuntimeError('missing thread capabilities')
 hi=[int(x) for _,x in cpus];order=sorted(range(8),key=lambda n:(hi[2*n],-n))
 if min(hi)<=0:raise RuntimeError('empty CPPC rank')
 print('H255 lowest ranks',order[:2],'preferred', [i for i in range(8) if hi[2*i]==max(hi)])
 if not expected:return
 m=re.search(r'ecore=(\d+)\(mask=0x([\da-fA-F]+),cap=(\d+)\)',s)
 if not m:raise RuntimeError('missing virtual core status')
 count,cap,fg,norm=expected
 mask=sum(3<<(2*i) for i in order[:count]);print('cluster',count,'mask',hex(mask),'cap',cap,'FG',fg,'NM',norm)
 if (int(m[1]),int(m[2],16),int(m[3]))!=(count,mask,cap):raise RuntimeError('cluster readback')
 if 'dcfg=%d dcnm=%d'%(fg,norm) not in s:raise RuntimeError('task ceilings')

def main():
 def get(k):return sp.check_output(['sysctl','-n','debug.phxs0ix_'+k],text=True).strip()
 def ctl(k):
  p=P('/Users/Shared/gpu/ctl')/k
  return p.read_text().strip() if p.is_file() else 'auto'
 stat=get('clpc_stat');print(stat.splitlines()[0]);verify(stat,None)
 if sys.argv[1:]==['--rank']:return
 ac=int('AC Power' in sp.check_output(['pmset','-g','batt'],text=True).splitlines()[0]);tier=ctl('clpc');placement=ctl('choose-cpu')
 if int(get('clpc_ac'))!=ac or int(get('clpc_down_hold_us'))!=(1500 if ac else 4000):raise RuntimeError('power source or hold')
 dynamic=get('clpc')=='2';steer=get('choose_cpu')=='2'
 if tier in ('auto','sprint','eco') and ctl('cppc-mode')=='auto' and not dynamic:raise RuntimeError('dynamic scheduling deferred or guarded')
 if dynamic and placement=='auto' and not steer:raise RuntimeError('steering not active')
 if dynamic:
  table={'auto':[0,32,96,176,224,16,48,136,184,192],'sprint':[0,16,80,160,224,16,32,96,160,176],'eco':[0,32,112,176,224,32,112,176,216,232]}
  if [int(get('clpc_epp_'+q+'_'+p)) for p in ('ac','dc') for q in ('rt','fg','norm','util','bg')]!=table[tier]:raise RuntimeError('EPP matrix')
 pair={'0':(0,0),'1':(1,108),'2-eco':(2,84),'2-nom':(2,0)}.get(ctl('ecore'),(2,108)) if dynamic and steer and not ac else (0,0)
 caps={'auto':(180,152),'eco':(168,145)}.get(tier,(0,0)) if dynamic and not ac else (0,0)
 verify(stat,pair+caps)
if __name__=='__main__':main()
