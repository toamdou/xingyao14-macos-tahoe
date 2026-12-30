"""Extend the existing R28 login audit once, preserving its natural-boot and ready checks."""
from pathlib import Path as P
import hashlib,os,plistlib,sys,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];h=root/'R28';post=h/'postboot.py'
agent=P.home()/'Library/LaunchAgents/local.xingyao.r28audit.plist'
args=plistlib.loads(agent.read_bytes())['ProgramArguments']
assert args==['/usr/bin/python3','-IB',str(post),sp.check_output(['sysctl','-n','kern.bootsessionuuid'],text=True).strip()]
assert not (h/'tmp/next-boot.log').exists()
text=post.read_text();orig=root/'R33/tmp/postboot-r32.py'
if not orig.exists():
 assert hashlib.sha256(post.read_bytes()).hexdigest()=='1c798f627af26643966a3a76ce842ef86aa610f963b91365e53a4b9eef21e117'
 orig.write_text(text)
assert hashlib.sha256(orig.read_bytes()).hexdigest()=='1c798f627af26643966a3a76ce842ef86aa610f963b91365e53a4b9eef21e117'
new=orig.read_text()+'''  if script==audit:audit_success=(rc==0)
 if audit_success and audit=='../R32/audit.py':
  suite=here.parent/'Xingyao/ports/Xingyao14/R33/after.py'
  rc=sp.run(['/usr/bin/python3','-IB',suite,'--run'],stdout=f,stderr=sp.STDOUT).returncode
  print('R33 regression',rc,file=f,flush=True)
 else:print('R33 skipped, R32 not confirmed',file=f,flush=True)
'''
prior=new
new=new.replace(' for script in [audit,',""" if audit=='../R32/audit.py':
  import hashlib
  daemon=P('/Users/Shared/gpu/xywake')
  if hashlib.sha256(daemon.read_bytes()).digest()!=hashlib.sha256((here.parent/'R32/payload/xywake').read_bytes()).digest():audit='../R33/audit.py'
 for script in [audit,""").replace("if audit_success and audit=='../R32/audit.py':", "if audit_success and audit in ('../R32/audit.py','../R33/audit.py'):")
assert text in (new,prior,orig.read_text());compile(new,str(post),'exec')
for f in src.glob('*.py'):compile(f.read_text(),str(f),'exec')
for ok in [True,False]:
 calls=[]
 class Fake:
  STDOUT=0
  def run(self,args,**kw):
   calls.append(str(args[2]));self.returncode=int(not ok and 'audit' in str(args[2]));return self
 import io
 exec('if True:\n'+new[new.index(' for script in '):],dict(audit='../R32/audit.py',here=h,sp=Fake(),f=io.StringIO()))
 assert len(calls)==2+int(ok) and calls[1]=='wake-trace.py'
tmp=post.with_suffix('.new');tmp.write_text(new);os.replace(tmp,post)
print('Next boot: audit success/failure dispatch verified')
