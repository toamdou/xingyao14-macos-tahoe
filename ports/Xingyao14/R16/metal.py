import hashlib,os,sys,tempfile,shutil,subprocess as sp
from pathlib import Path as P
root=P(__file__).resolve().parents[1]
src=root/'Wujie/scripts/macos/build-out/native-metal/NVMTLDriver.bundle'
link=P('/Library/GPUBundles/NVMTLDriver.bundle')
dst=P('/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU/Native/NVMTLDriver.bundle')
save=P('/var/root/Xingyao-R16/Metal-v62')
exe='Contents/MacOS/NVMTLDriver'
old='bd3ed5d4b54b1a1976ba0e270ffb923456f2fd420cf649844e9545cd5179b1b9'
new='660ed0de12fd0093049f44908197e296c96f85f48bd2a21c3c9cf95137e9cab0'
def check(ok):
 if not ok:raise RuntimeError('Unexpected Metal state. Stop.')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def signed(bundle):sp.run(['/usr/bin/codesign','--verify','--strict',bundle],check=True)
def put(f,h):
 with tempfile.TemporaryDirectory(dir=(dst/exe).parent) as d:
  tmp=P(d)/'candidate';shutil.copyfile(f,tmp);tmp.chmod(0o755);check(sha(tmp)==h);os.replace(tmp,dst/exe)
def run(action):
 check(link.resolve(strict=True)==dst and not (dst/exe).is_symlink());signed(dst)
 current=sha(dst/exe);check(current in [old,new])
 if action=='undo':
  check(sha(save)==old)
  if current==new:put(save,old)
  signed(dst);return
 signed(src);check(sha(src/exe)==new)
 for f in ['Contents/Info.plist','Contents/_CodeSignature/CodeResources']:check(sha(src/f)==sha(dst/f))
 if action=='check':print('disk',current);return
 check(action=='install');save.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if not save.exists():
  check(current==old)
  with tempfile.TemporaryDirectory(dir=save.parent) as d:
   tmp=P(d)/'old';shutil.copyfile(dst/exe,tmp);check(sha(tmp)==old);os.replace(tmp,save)
 check(sha(save)==old)
 if current==new:return
 try:
  put(src/exe,new);signed(dst);check(sha(dst/exe)==new)
 except BaseException:
  put(save,old);signed(dst);raise
if __name__=='__main__':
 action=sys.argv[1];check(action=='check' or os.geteuid()==0)
 if action=='install':
  check(not any(P('/var/db',i+'.pending').exists() for i in ['phxboot','vcnboot']))
  check(sha(P('/Users/Shared/gpu/phxboot.sh'))=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c')
  check(sha(P('/Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel'))=='420b4e5f628b478002fb2604fb03676d8972c6d3967babbc9d39e58c020a2147')
 run(action);print('verified',sha(dst/exe))
