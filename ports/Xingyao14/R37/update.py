from pathlib import Path as P
import os,sys,json,subprocess as sp,hashlib,fcntl,plistlib,tempfile
here=P(__file__).resolve().parent;root=here.parent
os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(ok,why):
 if not ok:raise RuntimeError(str(why))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v,digest in [('R36','27659486b682f6b193db85c75a21822cc2008278b51f7c7470f81f7edad9f258'),('R32','05b2db48e6308adc2f1dcd83dbd46d4d65f9b7033b3796f242c56803a807dff2'),('R37',None)]:
 if digest:need(sha(root/v/'SHA256SUMS')==digest,v)
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=root/v,check=True,stdout=sp.DEVNULL)
sys.path.insert(0,str(root/'R32'));import install as r
b=r.u.base;fp=r.fp;app=r.u.app;new=here/app.name;old=root/'R28/payload/PhxBringup.kext';driver=root/'R36/bringup/build/PhxBringup.kext';backup=P('/var/root/Xingyao-R37')
expected=fp(old);expected['Contents/MacOS/PhxBringup']='6b387cebba34190630dfedacd55a503a0bc9b40e3854e4cecea73206818f4c70'
need(fp(driver)==expected,'candidate');r.u.signed(driver);r.u.signed(new)
def checkapp(active):
 need(fp(app)==json.loads(((here if active else root/'R36')/'app-manifest.json').read_text()),app);r.u.signed(app)
 need(fp(new)==json.loads((here/'app-manifest.json').read_text()),new)
def checkruntime():
 need(sha(r.u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
 need(sha(r.GPU/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 need('AC Power' in r.read('pmset','-g','batt'),'power source')
 need(not any(p.exists() for p in (P('/var/db/phxboot.pending'),P('/var/db/vcnboot.pending'),r.GPU/'phxboot-off')),'guard')
 need(r.read('sysctl','-n','debug.phx_hang_kills','debug.nvaccel_iop_fail','debug.phxfb_zc_faults','debug.phx_pm_state','debug.phxfb_zerocopy').split()==['0','0','0','1','0'],'health')
def apply(oc,gpu,back,action,tmp):
 dst=oc/'Kexts/XY74Bringup.kext';cfg=oc/'config.plist';digest=r.verify_config(cfg);saved=back/'changes';undo=action=='undo-r37'
 sp.run([root/'R28/ocvalidate',cfg],check=True,stdout=sp.DEVNULL)
 need(any(e['BundlePath']==dst.name and e['Enabled'] for e in plistlib.loads(cfg.read_bytes())['Kernel']['Add']),'EFI entry')
 paths=[(dst,driver),(app,new)]
 def verify(active):
  need(sha(cfg)==digest and fp(dst)==fp(driver if active else old),'EFI drift');r.u.signed(dst);checkapp(active)
 verify(undo)
 if undo:
  r.transaction(paths,saved,True);verify(False);return
 checkruntime();back.mkdir(mode=0o700,exist_ok=False);archive=back/'EFI.tar'
 sp.run(['tar','-cf',archive,'-C',oc.parent.parent,'EFI'],check=True)
 for p in [cfg,*[p for p in dst.rglob('*') if p.is_file()]]:need(sp.check_output(['tar','-xOf',archive,p.relative_to(oc.parent.parent)])==p.read_bytes(),p)
 verify(False);checkruntime();r.transaction(paths,saved,False)
 try:
  verify(True);need(fp(saved/'0')==fp(old) and fp(saved/'1')==json.loads((root/'R36/app-manifest.json').read_text()),'backup')
 except BaseException:r.transaction(paths,saved,True);raise
 print('R37 EFI, config, app and backups verified')
def test():
 checkapp(False);checkruntime()
 with tempfile.TemporaryDirectory(dir=here/'tmp') as t:
  d=P(t);paths=[(d/'XY74Bringup.kext',driver),(d/app.name,new)]
  for (dst,_),source in zip(paths,[old,app]):b.copy(source,dst)
  for i in range(2):
   orig=b.replace
   def fail(dst,src):
    if src==paths[i][1]:raise OSError('injected')
    orig(dst,src)
   b.replace=fail
   try:r.transaction(paths,d/str(i),False)
   except OSError as e:need(str(e)=='injected',e)
   else:raise RuntimeError('missing failure')
   finally:b.replace=orig
   need(fp(paths[0][0])==fp(old) and fp(paths[1][0])==fp(app),'rollback')
  r.transaction(paths,d/'backup',False);r.transaction(paths,d/'backup',True)
  need(fp(paths[0][0])==fp(old) and fp(paths[1][0])==fp(app),'undo')
 print('R37 failure injection and rollback passed')
if __name__=='__main__':
 action,=sys.argv[1:]
 if action=='test':test();sys.exit()
 if action=='verify':checkapp(True);print('R37 app verified');sys.exit()
 need(action in ('install','undo') and os.geteuid()==0,'local admin')
 if action=='install':sp.run(['/usr/bin/python3','-IB',root/'R36/update.py','verify'],check=True);checkruntime()
 b.BACK=backup;b.apply=apply
 with open('/var/root/.xy28.lock','a') as f:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);b.main('undo-r37' if action=='undo' else action)
