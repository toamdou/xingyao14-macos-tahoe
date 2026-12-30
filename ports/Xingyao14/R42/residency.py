"""Collect one private, bounded record after the existing power daemon finishes its wake sample."""
import os,sys,json,plistlib,re,subprocess as sp,time,fcntl
from pathlib import Path as P
src=P(__file__).resolve().parent;d=src.parents[3]/'R42/tmp';os.umask(0o077)
label='local.xingyao.r42residency';agent=P.home()/'Library/LaunchAgents'/(label+'.plist');domain='gui/'+str(os.getuid())
watch=P('/Users/Shared/gpu/r20-wakes.log')
config=dict(Label=label,ProgramArguments=['/usr/bin/python3','-IB',str(src/'residency.py')],WatchPaths=[str(watch),str(watch.with_name('r18-wake.txt'))],RunAtLoad=True,ProcessType='Background',ThrottleInterval=15)
def read(*args):return sp.check_output(args,text=True,stderr=sp.DEVNULL,timeout=6).strip()
def decode(v):
 states={}
 for n,s in re.findall(r'\b(15b9|15ba|15c0|15c1|1668|1669)=([0-9a-f]+)',v):
  x=int(s,16);states[n]=None if x>=65535 else dict(D=x&3,PME=bool(x&256))
 return states
def parse(t,cycle):
 a=dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',t))
 if a.get('cycle')!=cycle or not all(k in a for k in ('smu','sw','hint','fch','table')) or not a['hint'] or not a['table']:return None
 return a
if sys.argv[1:]==['register']:
 with agent.open('xb') as f:plistlib.dump(config,f)
 sp.run(['launchctl','bootstrap',domain,agent],check=True);sys.exit()
if sys.argv[1:]==['undo']:
 assert plistlib.loads(agent.read_bytes())==config
 sp.run(['launchctl','bootout',domain+'/'+label],check=True);agent.unlink();sys.exit()
if sys.argv[1:]==['test']:
 assert decode('15ba=103 1668=0 1669=10000')=={'15ba':{'D':3,'PME':True},'1668':{'D':0,'PME':False},'1669':None}
 t='cycle=4 table=3 hint=1 sw=7500000000 smu=7390000000 fch=7389000000';assert parse(t,4)['smu']==7390000000 and parse(t,3)==parse('cycle=4 unavailable',4)==None
 print('PMCSR and overnight sample tests passed');sys.exit()
keys='phxs0ix_sleeps phxs0ix_last_ms phxs0ix_last_sleep_type phxs0ix_pmc_oshint_err phxs0ix_pmc_idlemask_q phxs0ix_pmc_idlemask_act phxs0ix_blockers phxs0ix_s0i3_last_us phxs0ix_fch_s0i3_us xy24_usb xy32_pep_stage xy24_entered xy24_exited xy24_kb_sleep xy24_kb_wake phx_wake_fence_ok phx_deep_idle_wakes phx_hang_kills phxfb_bl_dark'.split()
values=read('sysctl','-n',*['debug.'+k for k in keys]).splitlines();assert len(values)==len(keys)
a=dict(zip(keys,values));cycle=int(a['phxs0ix_sleeps']);boot=int(re.search(r'sec = (\d+)',read('sysctl','-n','kern.boottime'))[1]);a['session']=[boot,cycle];a['pci']=decode(a.pop('xy24_usb'))
if not cycle:sys.exit()
try:a['residency']=parse(read('sysctl','-n','debug.xy41_time'),cycle)
except sp.CalledProcessError:a['residency']=None
irq=read('sysctl','-n','debug.phxs0ix_ioapic_wake');a['inputs']=dict(re.findall(r'\b(irq1_q|irq7_q|irq9_q|pin8|pad|rapid|dsm0|len|mask|dsm7|dsm8|msin|msout|kbin)=([^ ]+)',irq))
a['pending']=[int(x) for x in re.findall(r' wp(\d+)=',read('sysctl','-n','debug.phxs0ix_gpio_diag'))]
nodes=plistlib.loads(sp.check_output(['ioreg','-arc','OpenUSB4','-d1'],timeout=6));a['nhi']=[{k:x.get(k) for k in ('AMDControllerFunction','AMDState','XY42SleepD3','XY42PolicyRestored','XY51SLPR','XY51RouterResult','XY57WakePMCSR','XY57WakeWaitMs')} for x in nodes]
# R57 may retain the display domain with no SMU table. Preserve the independent SSC evidence.
try:
 edge=read('sysctl','-n','debug.xy57_edges')
 if edge.startswith('cycle='+str(cycle)+' ') and 'fchUs=' in edge:
  a['edge']=dict(re.findall(r'(\w+)=([^ ]+)',edge))
  keys57='phx56_totalms phx56_pcims phx56_testms phx56_dcnms phx56_gcms phx56_smutimeouts phx56_testresp phx56_testarg phx56_ifresp phx56_ifversion phx_pm_state phx_pm_updates phx_wake_flags phx_wake_stage phxs0ix_rtc_blocked phxs0ix_hpet_fixes phxs0ix_pmc_scr1_q phxs0ix_pmc_scr4_q phxs0ix_pmc_scr1_act phxs0ix_pmc_scr4_act'.split()
  a['wake']=dict(zip(keys57,read('sysctl','-n',*['debug.'+k for k in keys57]).splitlines()))
except (sp.CalledProcessError,sp.TimeoutExpired):pass
if read('sysctl','-n','debug.phxs0ix_sleeps')!=str(cycle):sys.exit()
with (d/'cycles.jsonl').open('a+') as f:
 fcntl.flock(f,fcntl.LOCK_EX);f.seek(0);lines=f.readlines()
 if lines and json.loads(lines[-1])['session']==a['session']:sys.exit()
 if len(lines)>=256:f.seek(0);f.truncate();f.writelines(lines[-127:])
 f.write(json.dumps(a,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
print('cycle',cycle,'NHI',a['nhi'],'residency',a['residency'])
