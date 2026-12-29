from pathlib import Path as P
import subprocess as sp,shutil,os,hashlib,time,sys
h=P(__file__).resolve().parent;f=P('/usr/local/libexec/ntidd');b=P('/var/root/Xingyao-R21');j='system/com.lzhoang2801.ntidd';ctl='/usr/local/bin/ntidctl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(v,msg):
 if not v:raise RuntimeError(msg)
def read(*a):return sp.check_output(a,text=True).strip()
def run(*a):sp.run(a,check=True)
def setdaemon(src):
 tmp=f.with_name('ntidd.r21-stage');check(not tmp.exists() and not tmp.is_symlink(),'staging');run('install','-m755','-o','root','-g','wheel',src,tmp);run('codesign','--verify','--strict',tmp);run('launchctl','kill','SIGTERM',j)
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
def mins():return next(int(l.split()[1]) for l in read('pmset','-g','custom').split('AC Power:')[0].splitlines() if l.split() and l.split()[0]=='sleep')
undo=sys.argv[1]=='undo';src=h/'build/ntidd'
check(os.geteuid()==0 and not f.is_symlink(),'root');check(sha(f)==(sha(src) if undo else 'b38e311b9d3455a348042a5518a0b870d0265f6a7a05cd72382a5aa920ce6af6'),'baseline');run('codesign','--verify','--strict',src)
r=read(ctl,'status');print(r.split('sensor=')[0]);check('op=enroll' not in r,'enroll active');check(mins()==(15 if undo else 1),'battery preference changed')
if not undo:
 if b.exists():
  check(sha(b/'ntidd')==sha(f),'backup differs');b.rename(b.with_name(b.name+'-previous-'+str(time.time_ns())))
 b.mkdir(mode=0o700);shutil.copy(f,b/'ntidd');check(sha(f)==sha(b/'ntidd'),'backup');(b/'pmset.txt').write_text(read('pmset','-g','custom'));os.sync()
else:shutil.copy(f,b/'new');check(sha(b/'ntidd')=='b38e311b9d3455a348042a5518a0b870d0265f6a7a05cd72382a5aa920ce6af6','rollback')
try:
 setdaemon(b/'ntidd' if undo else src);run('pmset','-b','sleep','1' if undo else '15');check(mins()==(1 if undo else 15),'sleep readback')
except BaseException:
 run('pmset','-b','sleep','15' if undo else '1');setdaemon(b/'new' if undo else b/'ntidd');raise
print('PASS battery idle sleep',mins())
