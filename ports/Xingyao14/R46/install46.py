from pathlib import Path as P
import ctypes,fcntl,hashlib,json,os,shutil,subprocess as sp,sys,tempfile
os.umask(0o077);os.environ['PATH']='/usr/bin:/bin:/usr/sbin:/sbin'
d=P(__file__).resolve().parent;app=P('/Applications/XingyaoControlCenter.app');back=P('/var/root/Xingyao-R46')/app.name
new=d/app.name;old=d.parent/'R44'/app.name
def need(x,k):
 if not x:raise RuntimeError(str(k))
def digest(p):
 need(p.is_dir() and not p.is_symlink(),p)
 m={}
 for f in sorted(p.rglob('*')):
  need(not f.is_symlink() and not f.stat().st_mode&0o022,f)
  if f.is_file():m[str(f.relative_to(p))]=hashlib.sha256(f.read_bytes()).hexdigest()
 sp.run(['codesign','--verify','--strict',p],check=True)
 return hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
def swap(a,b):
 fn=ctypes.CDLL(None,use_errno=True).renamex_np
 fn.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint]
 if fn(os.fsencode(a),os.fsencode(b),2):raise OSError(ctypes.get_errno(),'renamex_np')
def replace(dst,src,before,after,check=digest):
 with tempfile.TemporaryDirectory(dir=dst.parent,prefix='.xy46-') as tmp:
  stage=P(tmp)/dst.name;shutil.copytree(src,stage)
  need(check(stage)==after and check(dst)==before,'stage')
  swap(stage,dst)
  try:need(check(dst)==after and check(stage)==before,'commit')
  except BaseException:swap(stage,dst);raise
if __name__=='__main__':
 cmd,=sys.argv[1:];a,b=json.loads((d/'digests.json').read_text());need(a!=b and digest(old)==a and digest(new)==b,'sealed apps')
 if cmd in ('verify','preflight'):
  need(digest(app)==(b if cmd=='verify' else a),app);print(cmd,'signed bundle OK');sys.exit()
 need(os.geteuid()==0 and cmd in ('install','undo'),'local admin')
 with open('/var/root/.xy28.lock','a') as f:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if cmd=='install':
   need(digest(app)==a,'prior');back.parent.mkdir(mode=0o700);shutil.copytree(app,back);need(digest(back)==a,'backup');replace(app,new,a,b)
  else:need(digest(back)==a,'backup');replace(app,back,b,a)
  print('verified',cmd)
