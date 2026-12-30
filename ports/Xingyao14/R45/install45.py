from pathlib import Path as P
import ctypes,os,sys,subprocess as sp,hashlib,shutil,fcntl,time,plistlib,signal
D=P(__file__).resolve().parent;G=P('/Users/Shared/gpu');B=P('/var/root/Xingyao-R45');flag=G/'zcperm-disable';lease=P('/var/run/xy101.trial')
os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(x,why):
 if not x:raise RuntimeError(str(why))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(*a):return sp.check_output(a,text=True,timeout=10).strip()
hal=P('/Library/Audio/Plug-Ins/HAL/XingyaoAudio.driver');new=D/'hal/build'/hal.name
oldhash='9b34ac040adff87ec192a688b27b49d42a180ac9971d0a9f3ac6e4a1dc2504af';newhash='f6fb87cf9d42d187ae305ee88d5149481367fff99a6191ce53482695df7789e7'
def verify(p,h):
 need(not p.is_symlink() and not any(f.is_symlink() for f in p.rglob('*')),p)
 need({str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}=={'Contents/MacOS/XingyaoAudio':h,'Contents/Info.plist':'0a73d8583bf9ac958d69addaceb04d5090fa1d9759b908bcbe535195a8558511','Contents/_CodeSignature/CodeResources':'6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b'},p)
 sp.run(['codesign','--verify','--strict',p],check=True)
def swap(a,b):
 # Darwin RENAME_SWAP keeps a complete signed bundle at both names.
 f=ctypes.CDLL(None,use_errno=True).renamex_np
 f.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint]
 if f(os.fsencode(a),os.fsencode(b),2):raise OSError(ctypes.get_errno(),'bundle swap')
def replace(source,before,after):
 import tempfile
 with tempfile.TemporaryDirectory(dir=hal.parent,prefix='.xy45-') as tmp:
  stage=P(tmp)/'candidate.driver';shutil.copytree(source,stage);verify(stage,after);verify(hal,before)
  swap(stage,hal)
  try:verify(hal,after);verify(stage,before)
  except BaseException:swap(stage,hal);raise
  print('HAL installed for next load; active audio left running',flush=True)
def audio():
 verify(new,newhash);need('AVX2' in read('sysctl','-n','machdep.cpu.leaf7_features'),'AVX2')
 old=B/hal.name
 if B.exists():
  verify(old,oldhash)
  if sha(hal/'Contents/MacOS/XingyaoAudio')==newhash:verify(hal,newhash);return
 else:
  verify(hal,oldhash);B.mkdir(mode=0o700);shutil.copytree(hal,old);verify(old,oldhash)
 replace(new,oldhash,newhash)
def sse():
 need(flag.is_file() and (G/'zerocopy-off').is_file() and (G/'ctl/zerocopy').read_text().strip()=='0','SSE markers')
 need(not lease.exists() and read('sysctl','-n','debug.phxfb_zerocopy')=='0','SSE')
 for n in ('zcperm','zc90'):need('state = running' not in read('launchctl','print','system/local.xingyao.'+n),n)
if __name__=='__main__':
 cmd,=sys.argv[1:];sse()
 if cmd=='verify':verify(hal,newhash);print('Signed HAL on disk, SSE active');sys.exit()
 need(os.geteuid()==0 and cmd in ('install','undo'),'local admin')
 with open('/var/root/.xy28.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if cmd=='undo':replace(B/hal.name,newhash,oldhash)
  else:audio()
