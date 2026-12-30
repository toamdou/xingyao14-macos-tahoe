"""Install the signed control center and the two matching policy scripts together."""
import subprocess as sp,sys,os,hashlib,fcntl,json,tempfile
from pathlib import Path as P
d=P(__file__).resolve().parent;root=d.parent;os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(ok,msg):
 if not ok:raise RuntimeError(str(msg))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder,digest in [('R33','392b4df0b06c0d2d402df23df667a2de44960957acf60fa97bb7dc005df80254'),('R32','05b2db48e6308adc2f1dcd83dbd46d4d65f9b7033b3796f242c56803a807dff2'),('R34',None)]:
 path=root/folder
 if digest:need(sha(path/'SHA256SUMS')==digest,folder)
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=path,stdout=sp.DEVNULL,check=True)
sys.path.insert(0,str(root/'R32'));import install as r
app=r.u.app;old=root/'R29/app-manifest.json';need(sha(old)=='758c1bab04979090273483409a107f64c2e2b71f6be862dc6e30b5de6c4ffdf7','R29')
paths=[(r.GPU/n,d/n) for n in ['r20-policy.py','phxcppcd.sh']]+[(app,d/app.name)]
backup=P('/var/root/Xingyao-R34')
def verify(active):
 for dst,src in r.layout(r.GPU,P('offline'))[:-2]:
  if dst.name in ('xywake','xy-wifi-wake'):src=root/'R33'/dst.name
  if active and dst.name=='phxcppcd.sh':src=d/dst.name
  need(r.fp(dst)==r.fp(src),dst);r.validate(dst)
 need(r.fp(paths[0][0])==r.fp((d if active else root/'R28/payload')/'r20-policy.py'),'policy')
 need(r.fp(app)==json.loads((d/'app-manifest.json' if active else old).read_text()),app)
 need(r.fp(d/app.name)==json.loads((d/'app-manifest.json').read_text()),'candidate')
 r.u.signed(app);r.u.signed(d/app.name)
 for dst,_ in paths:
  for f in [dst,*dst.rglob('*')]:need(f.stat().st_uid==0 and not f.stat().st_mode&0o022,f)
 need(os.access(r.GPU/'phxcppcd.sh',os.X_OK),'daemon mode')
def test():
 verify(False)
 with tempfile.TemporaryDirectory(dir=d/'tmp') as tmp:
  t=P(tmp);mock=[(t/f.name,src) for f,src in paths]
  for (f,_),(real,_) in zip(mock,paths):r.u.base.copy(real,f)
  for undo in [False,True]:
   r.transaction(mock,t/'backup',undo)
   for (f,src),(real,_) in zip(mock,paths):need(r.fp(f)==r.fp(real if undo else src),f)
 print('Application and policy install/undo verified')
if __name__=='__main__':
 action,=sys.argv[1:]
 if action=='test':test()
 elif action=='verify':verify(True);print('R34 verified')
 else:
  need(action in ('install','undo') and os.geteuid()==0,'local admin required')
  undo=action=='undo'
  with open('/var/root/.xy28.lock','a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);verify(undo)
   need(not any(P(x).exists() for x in ['/var/db/phxboot.pending','/var/db/vcnboot.pending','/Users/Shared/gpu/phxboot-off','/Users/Shared/gpu/cppc-off']),'protection active')
   r.transaction(paths,backup,undo)
   try:verify(not undo)
   except BaseException:
    if not undo:r.transaction(paths,backup,True)
    raise
   print('R34',action,'verified')
