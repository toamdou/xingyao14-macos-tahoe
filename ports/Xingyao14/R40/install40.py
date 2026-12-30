from pathlib import Path as P
import sys,os,subprocess as sp,hashlib,plistlib,fcntl,re
D=P(__file__).resolve().parent;root=D.parent;G=P('/Users/Shared/gpu');B=P('/var/root/Xingyao-R40')
os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(v,m):
 if not v:raise RuntimeError(str(m))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v,h in [('R32','05b2db48e6308adc2f1dcd83dbd46d4d65f9b7033b3796f242c56803a807dff2'),('R39','7b1edbc3a948f9a858a620fdcda0ccc48e3b0ef5e70a6bf7d653ebe86fc9fdc4'),('R40',None)]:
 if h:need(sha(root/v/'SHA256SUMS')==h,v)
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=root/v,check=True,stdout=sp.DEVNULL)
sys.path.insert(0,str(root/'R32'));import install as r
b=r.u.base;fp=r.fp;old='159C29D5-A236-3076-ADA5-17262DFB9531';uid='FACC3713-9AC0-3607-8547-51404B6F8D89'
k='bringup/build/PhxBringup.kext';before=root/'R36'/k;after=D/k;binary='Contents/MacOS/PhxBringup'
expected=fp(before);need(expected[binary]=='6b387cebba34190630dfedacd55a503a0bc9b40e3854e4cecea73206818f4c70','R37');expected[binary]='3c982f3d0f976209a6d9aab9064b9a41e4692fec6437c30ba031f027fbbb7785'
need(fp(after)==expected and uid in r.read('dwarfdump','--uuid',after/binary),'R40');r.u.signed(after)
files=[(G/n,D/P(n).name) for n in ('bringup5.sh','r18-power.sh','vcnup/recover_vcn.sh')]
def runtime(active):
 for dst,src in files:
  base=root/'R39'/src.name
  need(base.read_text().count(old)==1 and src.read_bytes()==base.read_bytes().replace(old.encode(),uid.encode()),src)
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else base),dst)
  sp.run(['bash','-n',src],check=True)
 need(r.sha(r.u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
 need(sha(G/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 need((G/'ctl/r20-sleep').read_bytes()==b'safe\n','sleep')
 for n in ('phx-native-windowserver','zcperm-disable','zerocopy-off'):need((G/n).is_file(),n)
 for n in ('phxboot-off','phx-native-off','/var/db/phxboot.pending','/var/db/vcnboot.pending'):need(not os.path.lexists(G/n),n)
def health():
 batt=r.read('pmset','-g','batt');need('AC Power' in batt or int(re.search(r'(\d+)%',batt)[1])>=60,'charge')
 need(old in r.read('kmutil','showloaded').upper(),'baseline')
 need(r.read('sysctl','-n','debug.phx_hang_kills','debug.phxfb_zc_faults','debug.phxfb_zerocopy','debug.phx_pm_state').split()==['0','0','0','1'],'health')
 sp.run(['/usr/bin/python3','-IB',root/'R39/repair.py','verify'],check=True)
def apply(oc,gpu,back,action,tmp):
 cfg=oc/'config.plist';digest=r.verify_config(cfg);dst=oc/'Kexts/XY74Bringup.kext';paths=files+[(dst,after)];saved=B/'changes';undo=action=='undo-r40'
 need(any(e['Enabled'] and e['BundlePath']==dst.name for e in plistlib.loads(cfg.read_bytes())['Kernel']['Add']),'entry')
 def verify(active):
  runtime(active);need(sha(cfg)==digest and fp(dst)==fp(after if active else before),'EFI');r.u.signed(dst)
  sp.run([root/'R28/ocvalidate',cfg],check=True,stdout=sp.DEVNULL)
 verify(undo)
 if undo:r.transaction(paths,saved,True);verify(False);return
 B.mkdir(mode=0o700);archive=B/'EFI.tar';sp.run(['tar','-cf',archive,'-C',oc.parent.parent,'EFI'],check=True)
 for p in [cfg,*[p for p in dst.rglob('*') if p.is_file()]]:need(sp.check_output(['tar','-xOf',archive,p.relative_to(oc.parent.parent)])==p.read_bytes(),p)
 verify(False);health();r.transaction(paths,saved,False)
 try:
  verify(True)
  for i,p in enumerate([root/'R39'/src.name for _,src in files]+[before]):need(fp(saved/str(i))==fp(p),'backup')
 except BaseException:r.transaction(paths,saved,True);raise
 print('R40 EFI, ocvalidate, 3 UUID guards, safe sleep and backup verified')
action,=sys.argv[1:]
if action=='verify':runtime(True);print('R40 scripts verified');sys.exit()
if action=='preflight':runtime(False);health();print('R40 preflight passed');sys.exit()
need(os.geteuid()==0 and action in ('install','undo'),'local admin')
with open('/var/root/.xy28.lock','a') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if action=='install':runtime(False);health()
 b.BACK=B;b.apply=apply;b.main('undo-r40' if action=='undo' else action)
