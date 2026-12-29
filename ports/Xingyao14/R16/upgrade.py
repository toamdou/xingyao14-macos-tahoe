import os,sys,subprocess as sp,plistlib,shutil,tempfile
from pathlib import Path as P
here=P(__file__).resolve().parent;sys.path.insert(0,str(here));import r14 as r
from base import require,sha,transaction,fingerprint,GPU
import base
b=P('/var/root/Xingyao-R16/system');r.BACK=b;base.BACK=b;base.HERE=here
cfgsha='c1a96672ca37c6836a797636e65abd3be1b600842e9ca726c21eb44a2ead99bb'
def layout(oc):
 paths=[(GPU/i,here/i) for i in ('bringup5.sh','phxcppcd.sh')]+[(GPU/'vcnup/recover_vcn.sh',here/'recover_vcn.sh')]
 for i in ['PhxVADriver.bundle','AMDRadeonVADriver2.bundle','VideoPlugIns/PhxAV1VideoDecoder.bundle','VideoPlugIns/PhxAV1VideoEncoder.bundle']:
  paths.append((r.PHX/i,r.P/P(i).name))
 paths.extend([(r.VID/'PhxAV1VideoEncoder.bundle',r.P/'PhxAV1VideoEncoder.bundle'),(r.ACC,r.P/r.ACC.name)])
 for a,c in [('XY74Bringup','PhxBringup'),('XY74Idle','PhxS0ix'),('XY74Panel','XY74Panel')]:paths.append((oc/'Kexts'/(a+'.kext'),r.P/(c+'.kext')))
 return paths+[(r.KC,b/'candidate.kc')]
def apply(oc,gpu,back,action,tmp):
 paths=layout(oc);saved=b/'changes';cfg=oc/'config.plist'
 require(sha(cfg)==cfgsha,'OC changed');sp.run([here/'ocvalidate',cfg],check=True)
 base.RUNTIME.update({'recover_vcn.sh':''})
 if action=='undo-core':return transaction(paths,saved,True)
 require(not any(P('/var/db',f+'.pending').exists() for f in ['phxboot','vcnboot']),'pending')
 if action=='core':
  require(not b.exists(),'backup exists')
  require(sha(gpu/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
  for name,h in [('XY74Panel','94e41a40cca493d190143a4de918f3099ed4afe0eb23939f8d34adec3b5f19f3'),('XY74Bringup','0ada2d6db66ea223ded65fe839d24731d7edfb44808428717e4e3ad62e3f35ee'),('XY74Idle','bf1ff595e6e932235789483a116d81d34aba6dd91fe54cd4961791cfe34ddf74')]:
   require(sha(next((oc/'Kexts'/(name+'.kext')/'Contents/MacOS').iterdir()))==h,name)
  require(sha(r.ACC/'Contents/MacOS/PhxAccel')=='420b4e5f628b478002fb2604fb03676d8972c6d3967babbc9d39e58c020a2147','accel')
  for dst,src in paths[:-1]:
   require(dst.exists() and not dst.is_symlink(),dst)
   if src.is_dir():sp.run(['codesign','--verify','--strict',src],check=True)
   else:sp.run(['/bin/bash','-n',src],check=True)
  b.mkdir(mode=0o700)
  sp.run(['tar','-cf',b/'EFI.tar','-C',oc.parent.parent,'EFI'],check=True)
  sp.run(['tar','-tf',b/'EFI.tar'],stdout=sp.DEVNULL,check=True)
  require(sp.check_output(['tar','-xOf',b/'EFI.tar','EFI/OC/config.plist'])==cfg.read_bytes(),'EFI backup')
  base.copy(r.KC,b/'original.kc')
  sp.run(['tar','-cf',b/'runtime.tar','/Users/Shared/gpu','/Library/LaunchDaemons','/Library/Extensions/PhxAccel.kext',r.PHX,r.VID/'PhxAV1VideoEncoder.bundle'],check=True)
  sp.run(['tar','-tf',b/'runtime.tar'],stdout=sp.DEVNULL,check=True)
  r.stage(b/'candidate.kc');require(sha(r.KC)==sha(b/'original.kc'),'KC changed')
  transaction(paths,saved,False)
 try:
  rows=plistlib.loads((saved/'changes.plist').read_bytes());require(len(rows)==len(paths),'count')
  for n,(dst,src) in enumerate(paths):
   require(fingerprint(dst)==rows[n]['after']==fingerprint(src),dst);require(fingerprint(saved/str(n))==rows[n]['before'],dst)
   if dst.is_dir():sp.run(['codesign','--verify','--strict',dst],check=True)
  require(sha(cfg)==cfgsha,'config');require(r.inspect(r.KC)==r.inspect(b/'original.kc'),'KC')
 except BaseException:
  if action=='core':transaction(paths,saved,True)
  raise
 print('R16 verified',len(paths),sha(r.KC))
if __name__=='__main__':
 os.umask(0o077);base.apply=apply
 base.main({'install':'core','verify':'verify','undo':'undo-core'}[sys.argv[1]])
