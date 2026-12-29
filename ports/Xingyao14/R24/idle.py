import sys,os,subprocess as sp,plistlib
from pathlib import Path as P
root=P(__file__).resolve().parents[1];sys.path.insert(0,str(root/'R16/payload'));import base as b
os.umask(0o077);b.HERE=root/'R16';back=P('/var/root/Xingyao-R24');b.BACK=back
src=root/'R24/S0ix/build/PhxS0ix.kext'
def apply(oc,gpu,backup,action,tmp):
 dst=oc/'Kexts/XY74Idle.kext';paths=[(dst,src)];cfg=oc/'config.plist';save=back/'idle'
 b.require(b.sha(cfg)=='c1a96672ca37c6836a797636e65abd3be1b600842e9ca726c21eb44a2ead99bb','config')
 if action=='undo-core':return b.transaction(paths,save,True)
 b.require(b.sha(dst/'Contents/MacOS/PhxS0ix')=='2caa9629184097758762dd6d74dd7b5c26f5629f646d871d9c3b932d75f567ef','existing idle')
 b.require((src/'Contents/Info.plist').read_bytes()==(dst/'Contents/Info.plist').read_bytes(),'info')
 sp.run(['codesign','--verify','--strict',src],check=True)
 b.require('CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36' in sp.check_output(['dwarfdump','--uuid',src/'Contents/MacOS/PhxS0ix'],text=True),'new idle')
 back.mkdir(mode=0o700);tar=back/'EFI.tar';sp.run(['tar','-cf',tar,'-C',oc.parent.parent,'EFI'],check=True)
 for f in [cfg,dst/'Contents/MacOS/PhxS0ix']:b.require(sp.check_output(['tar','-xOf',tar,str(f.relative_to(oc.parent.parent))])==f.read_bytes(),'backup')
 os.sync()
 b.transaction(paths,save,False)
 try:
  sp.run([b.HERE/'ocvalidate',cfg],check=True);sp.run(['codesign','--verify','--strict',dst],check=True);b.require(b.fingerprint(dst)==b.fingerprint(src),'verify')
 except BaseException:b.transaction(paths,save,True);raise
 print('R24 idle verified')
b.apply=apply;b.main({'install':'core','undo':'undo-core'}[sys.argv[1]])
