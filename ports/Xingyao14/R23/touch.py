from pathlib import Path as P
import subprocess as sp,shutil,os,hashlib,time,sys
h=P(__file__).resolve().parent;f=P('/usr/local/libexec/ntidd');b=P('/var/root/Xingyao-R23-Touch');j='system/com.lzhoang2801.ntidd';ctl='/usr/local/bin/ntidctl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(v,msg):
 if not v:raise RuntimeError(msg)
def read(*a):return sp.check_output(a,text=True).strip()
def run(*a):sp.run(a,check=True)
def setdaemon(src):
 tmp=f.with_name('ntidd.r23-stage');check(not tmp.exists() and not tmp.is_symlink(),'staging');run('install','-m755','-o','root','-g','wheel',src,tmp);run('codesign','--verify','--strict',tmp);run('launchctl','kill','SIGTERM',j)
 for _ in range(12):
  if sp.run(['pgrep','-x','ntidd'],stdout=sp.DEVNULL).returncode==1:break
  time.sleep(1)
 else:tmp.unlink();raise RuntimeError('previous daemon still active')
 time.sleep(3);os.replace(tmp,f);run('launchctl','kickstart',j)
 for _ in range(75):
  time.sleep(1)
  try:r=read(ctl,'status')
  except sp.CalledProcessError:continue
  if _ in (0,5,14,29,44,60,74):print('bridge',_,r.split()[0],next((w for w in r.split() if w.startswith('kext_ret=')),'unknown'))
  if _==12 and 'connected=0' in r and 'kext_ret=0x0' in r:
   sp.run(['launchctl','kickstart','-k','system/com.apple.biometrickitd'])
  if 'connected=1' in r and 'kext_ret=0x0' in r:print('ntidd connected');return
 raise RuntimeError('ntidd bridge unavailable')
undo=sys.argv[1]=='undo'
new=h/'build/ntidd';prev=h.parent/'R21/build/ntidd'
check(os.geteuid()==0 and not f.is_symlink() and sha(f)==sha(new if undo else prev),'baseline')
run('codesign','--verify','--strict',new)
for _ in range(12):
 if 'op=idle' in read(ctl,'status'):break
 time.sleep(1)
else:raise RuntimeError('sensor busy')
if not undo:
 b.mkdir(mode=0o700);shutil.copy(f,b/'ntidd');os.sync()
else:shutil.copy(f,b/'new')
check(sha(b/'ntidd')==sha(prev),'backup')
try:setdaemon(b/'ntidd' if undo else new)
except BaseException:
 if sha(f)!=sha(prev if not undo else new):setdaemon(b/'ntidd' if not undo else b/'new')
 raise
check(sha(f)==sha(prev if undo else new),'installed image')
print('PASS FT9365')
