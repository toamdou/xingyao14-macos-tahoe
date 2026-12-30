d=root/'R54';backup=P('/var/root/Xingyao-R54');app=P('/Applications/XingyaoControlCenter.app');new=d/app.name;idle=d/'idle/build/PhxS0ix.kext'
changes=[(G/'r18-power.sh',d/'r18-power.sh'),(G/'phxcppcd.sh',d/'phxcppcd.sh'),(G/'r20-policy.py',d/'r20-policy.py'),(app,new)]
def sign(p):r.read('codesign','--verify','--strict',p)
def check(active):
 sign(app);sign(new);sign(idle)
 need(uuid(idle) in (d/'r18-power.sh').read_text(),'UUID')
 for dst,src in changes:
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022,dst)
  if active:need(fp(dst)==fp(src),dst)
 for dst,src in files[1:]:need(fp(dst)==fp(src),dst)
 if not active:
  runtime(True);need(fp(changes[1][0])==fp(root/'R47/phxcppcd.sh') and sha(changes[2][0])=='f19e036845ad948bdad7832f8ff0707ae137d681fe012c004304d371e95525ba','old policy')
  need(fp(app)==fp(d/'tmp/prior.app'),'app drift')
 for n in ['r18-power.sh','phxcppcd.sh']:sp.run(['bash','-n',d/n],check=True)
def apply54(oc,gpu,back,action,tmp):
 undo=action.startswith('undo');cfg=oc/'config.plist';k=oc/'Kexts';saved=backup/'changes';base=oc/'config.before-wifi149.plist'
 need(sha(base)==r.u.cfgsha,'config base');obj=plistlib.loads(r.wifi_variant(base.read_bytes()));obj['ACPI']['Add'].append(dict(Enabled=True,Comment='HPT EC0 native Modern Standby methods',Path='SSDT-XY51.aml'))
 need(cfg.read_bytes()==plistlib.dumps(obj,sort_keys=False) and fp(oc/'ACPI/SSDT-XY51.aml')==fp(D/'SSDT-XY51.aml'),'config')
 sp.run([root/'R28/ocvalidate',cfg],stdout=sp.DEVNULL,check=True)
 for name,src in [('XY74Bringup',bring),('XY74Panel',panel),('OpenUSB4',newUsb)]:need(fp(k/(name+'.kext'))==fp(src),name)
 dst=k/'XY74Idle.kext';paths=changes+[(dst,idle)]
 check(undo);need(fp(dst)==fp(idle if undo else newIdle),'idle baseline')
 if not undo:
  health();backup.mkdir(mode=0o700);archive=backup/'EFI.tar';sp.run(['tar','-cf',archive,'-C',oc.parent.parent,'EFI'],check=True)
  for f in [cfg,*[p for p in dst.rglob('*') if p.is_file()]]:need(sp.check_output(['tar','-xOf',archive,f.relative_to(oc.parent.parent)])==f.read_bytes(),f)
  check(False)
 os.umask(0o022)
 r.transaction(paths,saved,undo)
 try:
  check(not undo);need(fp(dst)==fp(newIdle if undo else idle),'idle install');sign(dst)
  if not undo:
   for i,src in enumerate([D/'r18-power.sh',root/'R47/phxcppcd.sh',d/'tmp/prior.py',d/'tmp/prior.app',newIdle]):need(fp(saved/str(i))==fp(src),'backup '+str(i))
  need(os.access(app/'Contents/MacOS/XingyaoControlCenter',os.X_OK),'app executable')
 except BaseException:
  if not undo:r.transaction(paths,saved,True)
  raise
 print('R54 verified')
action,=sys.argv[1:]
if action=='verify':check(True);print('R54 app and policies verified');sys.exit()
if action=='preflight':check(False);health();print('R54 ready');sys.exit()
need(os.geteuid()==0 and action in ('install','undo'),'admin')
with open('/var/root/.xy28.lock','a') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);b.BACK=backup;b.apply=apply54;b.main('undo-r54' if action=='undo' else action)
