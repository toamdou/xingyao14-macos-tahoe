"""R32 to R33 user-space wake pair. No EFI, network changes or service restart."""
from pathlib import Path as P
import fcntl,hashlib,os,sys,tempfile,subprocess as sp
out=P(__file__).resolve().parent;base=out.parent/'R32';backup=P('/var/root/Xingyao-R33/wake');os.umask(0o077)
os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(ok,msg):
 if not ok:raise RuntimeError(str(msg))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
need(sha(base/'SHA256SUMS')=='05b2db48e6308adc2f1dcd83dbd46d4d65f9b7033b3796f242c56803a807dff2','R32 manifest')
for d in (out,base):sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=d,check=True,stdout=sp.DEVNULL)
sys.path.insert(0,str(base));import install as r
names=('xy-wifi-wake','xywake');paths=[(r.GPU/n,out/n) for n in names]
def verify(active):
 for dst,src in r.layout(r.GPU,P('offline'))[:-2]:
  if active and dst.name in names:src=out/dst.name
  need(r.fp(dst)==r.fp(src),dst);r.validate(dst)
 for _,src in paths:r.validate(src)
def test():
 verify(False);r.preflight(installed=True)
 with tempfile.TemporaryDirectory(dir=out/'tmp') as t:
  d=P(t);mock=[(d/dst.name,src) for dst,src in paths]
  for f,_ in mock:r.u.base.copy(base/'payload'/f.name,f)
  for mode in (False,True):
   r.transaction(mock,d/'backup',mode)
   for f,src in mock:need(sha(f)==sha(base/'payload'/f.name if mode else src),f)
 print('R33 pair install and rollback passed')
def update(action):
 need(action in ('install','undo') and os.getuid()==0,'local administrator required')
 with open('/var/root/.xy28.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  undo=action=='undo';verify(undo)
  if not undo:r.preflight(installed=True)
  r.transaction(paths,backup,undo)
  try:verify(not undo)
  except BaseException:
   if not undo:r.transaction(paths,backup,True)
   raise
  print('Wake pair verified',action,'no restart')
if __name__=='__main__':
 action,=sys.argv[1:]
 if action=='test':test()
 elif action=='verify':verify(True)
 else:update(action)
