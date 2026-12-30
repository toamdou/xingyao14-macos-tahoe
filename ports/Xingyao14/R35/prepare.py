from pathlib import Path as P
import os,hashlib,io
src=P(__file__).resolve().parent;root=src.parents[3];h=root/'R28';p=h/'postboot.py';baseline=root/'R34/tmp/postboot-r33.py'
assert hashlib.sha256(baseline.read_bytes()).hexdigest()=='c31bc0f7b2d6089d8663603b05754f02a625edbf918744166e889d3f1d49c93b'
assert not (h/'tmp/next-boot.log').exists()
s=baseline.read_text().replace(' for script in [audit,', ''' if audit=='../R33/audit.py':
  for version in ('R34','R35'):
   script=here.parent/version/'phxcppcd.sh'
   if script.is_file() and P('/Users/Shared/gpu/phxcppcd.sh').read_bytes()==script.read_bytes():audit='../'+version+'/audit.py'
 for script in [audit,''').replace("'../R33/audit.py'):","'../R33/audit.py','../R34/audit.py','../R35/audit.py'):")
compile(s,str(p),'exec')
for version in ('R34','R35'):
 for ok in (True,False):
  calls=[]
  class Fake:
   STDOUT=0
   def run(self,cmd,**kwargs):
    calls.append(str(cmd[2]));self.returncode=int(not ok and 'audit' in calls[-1]);return self
  exec('if True:\n'+s[s.index(' for script in [audit,'):],dict(audit='../'+version+'/audit.py',here=h,sp=Fake(),f=io.StringIO()))
  assert len(calls)==2+int(ok) and calls[1]=='wake-trace.py'
tmp=p.with_suffix('.tmp');tmp.write_text(s);os.replace(tmp,p);print('R34/R35 audit dispatch passed')
