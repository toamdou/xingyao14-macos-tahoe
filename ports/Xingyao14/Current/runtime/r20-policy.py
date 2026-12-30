"""P916F runtime settings. H255 CPPC and GPU writes stay in phxcppcd."""
import os,sys,fcntl,tempfile,subprocess as sp
from pathlib import Path as P
G=P('/Users/Shared/gpu');C=G/'ctl'
PRESETS={'balanced':('balanced','auto','1','auto','auto'),'eco':('cool','eco','0','silent','auto'),'perf':('balanced','sprint','1','max','auto'),'original':('original','off','','','auto')}
def plan(kind,v):
 if kind=='preset' and v in PRESETS:
  profile,tier,boost,gpu,idle=PRESETS[v]
  return {'xy101-profile':profile,'cppc-boost':boost,'gpu-cap':gpu,'idle-cstate':idle,'gfxoff':'1' if v!='original' else '',**plan('clpc',tier)}
 if kind=='clpc' and v in ('auto','sprint','eco','off','1','0'):
  return {'clpc':v,'choose-cpu':'auto' if v in ('auto','eco','sprint') else ('0' if v=='0' else '1'),'cppc-mode':'auto'}
 if kind=='ecore' and v in ('auto','0','1','2','2-eco','2-nom'):return {'ecore':v}
 if kind=='choose' and v in ('auto','off','0','1'):return {'choose-cpu':v}
 if kind=='sleep' and v in ('safe','media','board'):return {'r20-sleep':v}
 raise ValueError('unknown profile')
def put(f,data):
 if f.is_symlink():raise ValueError(f)
 if data is None:f.unlink(missing_ok=True);return
 with tempfile.NamedTemporaryFile(dir=f.parent,delete=False) as t:
  t.write(data);t.flush();os.fsync(t.fileno());os.fchmod(t.fileno(),0o644)
 try:os.replace(t.name,f)
 finally:P(t.name).unlink(missing_ok=True)
def change(c,values):
 if any((c/n).is_symlink() for n in values):raise ValueError('link')
 old={n:(c/n).read_bytes() if (c/n).exists() else None for n in values}
 done=[]
 try:
  for n,v in values.items():
   data=(v+'\n').encode();put(c/n,data);done.append(n)
   if (c/n).read_bytes()!=data:raise RuntimeError(n)
 except BaseException:
  for n in reversed(done):put(c/n,old[n])
  raise
if __name__=='__main__':
 if os.geteuid()!=0 or len(sys.argv)!=3:sys.exit(2)
 for d in [G,C]:
  if d.is_symlink() or d.stat().st_uid or d.stat().st_mode&0o022:sys.exit('unsafe control directory')
 if (C/'r15-static').exists() or (G/'phxboot-off').exists():sys.exit('保护模式已启用')
 if sys.argv[1]=='sleep' and (G/'r18-power-off').exists():sys.exit('上次唤醒未通过，请检查诊断')
 with (G/'.r20lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);change(C,plan(*sys.argv[1:]))
