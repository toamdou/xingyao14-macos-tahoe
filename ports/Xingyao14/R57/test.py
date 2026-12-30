from pathlib import Path as P
import os,re,json,subprocess as sp,tempfile,sys
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R57';t=d/'tmp';os.environ['TMPDIR']=str(t)
sp.run(['clang++','-std=c++17','-Wall','-Werror',s/'tests.cpp','-o',t/'test'],check=True)
logs=(t/'nhi.log').read_text();pm=re.findall(r'NHI[01].*?did move PMCSR to (0x[0-9a-f]+)',logs);sp.run([t/'test'],input='\n'.join(pm),text=True,check=True)
rows=[json.loads(x) for x in (r/'R42/tmp/cycles.jsonl').read_text().splitlines()][:58];caps=[x['residency'] for x in rows if x['residency']]
assert len(caps)==57 and all(not x['smu'] and not x['fch'] for x in caps)
assert all('USB3_0=' in x['phxs0ix_blockers'] and 'USB3_1/NHI1=' in x['phxs0ix_blockers'] for x in rows)
print('SW us',sum(x['sw'] for x in caps))
a=(d/'r18-power.sh').read_text();f=a[a.index('policy(){'):a.index('lastmode=invalid')]
for mode,deep,expect in [('safe','deep',0),('media','deep',2),('media','shallow',0),('board','deep',2),('invalid','deep',0)]:
 with tempfile.TemporaryDirectory(dir=t) as root:
  c=P(root)/'ctl';c.mkdir();(c/'sleep-mode').write_text(deep+'\n');(c/'r20-sleep').write_text(mode+'\n')
  out=sp.check_output(['bash','-eu','-c','G=$1; lastmode=invalid; ready(){ :; }; pad_ready(){ :; }; setval(){ echo "$1 $2"; };\n'+f+'\npolicy','mock',root],text=True);v=dict(x.split() for x in out.splitlines());assert v['phxs0ix_no_rtc_wake']==str(expect) and v['xy41_pad']=='1' and all(v[k]=='0' for k in ('phxs0ix_oshint','phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3'))
sys.path.insert(0,str(r/'R28/payload'));import base
with tempfile.TemporaryDirectory(dir=t) as root:
 paths=[];b=P(root)
 for i,(old,f) in enumerate([('R56','r18-power.sh'),('R56','idle/build/PhxS0ix.kext'),('R51','usb/build/PhoenixLab/OpenUSB4.kext')]):
  x=b/str(i);base.copy(r/old/f,x);paths.append((x,d/f))
 prev=[base.fingerprint(x) for x,_ in paths];base.transaction(paths,b/'backup',False);base.transaction(paths,b/'backup',True);assert prev==[base.fingerprint(x) for x,_ in paths]
print('5 policy paths, backup and rollback OK')
