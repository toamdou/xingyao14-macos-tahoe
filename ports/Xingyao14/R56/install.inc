d=root/'R56';B=P('/var/root/Xingyao-R56');after=d/'bringup/build/PhxBringup.kext';idle=d/'idle/build/PhxS0ix.kext';before=root/'R54/idle/build/PhxS0ix.kext'
names=['bringup5.sh','vcnup/recover_vcn.sh','r18-power.sh','xywake'];sources=[root/('R48' if i<2 else 'R55/wake')/P(n).name for i,n in enumerate(names)];changes=[(G/n,d/P(n).name) for n in names]
def check(active):
 for i,(dst,src) in enumerate(changes):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and fp(dst)==fp(src if active else sources[i]),dst)
  if i==3:r.read('codesign','--verify','--strict',src)
  else:
   sp.run(['bash','-n',src],check=True);need(src.read_text().count(uuid(after))==1 and uuid(bring) not in src.read_text(),src)
 for k in (newUsb,idle,panel):need(uuid(k) in (d/'r18-power.sh').read_text(),k)
 need(sha(G/'phxcppcd.sh')=='93151a9358b74a07a703890ae6c399986f776bd86e374ab8b76c0d23ba6b5abe','thermal guard')
 need(sha(G/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 need(r.sha(r.u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
def health():
 for n in ('phxboot-off','phx-native-off','r18-power-off','/var/db/phxboot.pending','/var/db/vcnboot.pending','/var/run/xy51-display'):need(not os.path.lexists(G/n),n)
 for n in ('phx-native-windowserver','zcperm-disable','zerocopy-off','gfxoff-off'):need((G/n).is_file(),n)
 loaded=r.read('kmutil','showloaded').upper();need(all(uuid(x) in loaded for x in (before,newUsb,bring,panel)),'loaded')
 need((G/'ctl/r20-sleep').read_text().strip()=='media','sleep')
 need(r.read('sysctl','-n','debug.phx_hang_kills','debug.phxfb_zc_faults','debug.phxfb_zerocopy','debug.nvaccel_iop_fail','debug.phxfb_bl_dark','debug.phx_pm_gfxoff').split()==['0']*6,'graphics')
 need(r.read('sysctl','-n','debug.phx_pm_state').strip() in ('-1','1'),'unsupported PM condition')
 need(int(r.read('sysctl','-n','debug.nvaccel_iop_ok'))>0,'frames')
 sp.run(['/usr/bin/python3','-IB',root/'R42/firmware.py'],check=True)
def apply56(oc,gpu,back,action,tmp):
 undo=action.startswith('undo');cfg=oc/'config.plist';k=oc/'Kexts';saved=B/'changes';base=oc/'config.before-wifi149.plist'
 need(sha(base)==r.u.cfgsha,'config base');obj=plistlib.loads(r.wifi_variant(base.read_bytes()));obj['ACPI']['Add'].append(dict(Enabled=True,Comment='HPT EC0 native Modern Standby methods',Path='SSDT-XY51.aml'))
 need(cfg.read_bytes()==plistlib.dumps(obj,sort_keys=False) and fp(oc/'ACPI/SSDT-XY51.aml')==fp(D/'SSDT-XY51.aml'),'config')
 sp.run([root/'R28/ocvalidate',cfg],stdout=sp.DEVNULL,check=True)
 paths=changes+[(k/'XY74Bringup.kext',after),(k/'XY74Idle.kext',idle)];old=sources+[bring,before]
 def audit(active):
  check(active)
  for name,src in [('XY74Panel',panel),('OpenUSB4',newUsb)]:need(fp(k/(name+'.kext'))==fp(src),name)
  for i in (4,5):
   dst,src=paths[i];need(fp(dst)==fp(src if active else old[i]) and uuid(dst)==uuid(src if active else old[i]),dst)
 audit(undo)
 if not undo:
  health();B.mkdir(mode=0o700);archive=B/'EFI.tar';sp.run(['tar','-cf',archive,'-C',oc.parent.parent,'EFI'],check=True)
  for f in [cfg,*[f for dst,_ in paths[4:] for f in dst.rglob('*') if f.is_file()]]:need(sp.check_output(['tar','-xOf',archive,f.relative_to(oc.parent.parent)])==f.read_bytes(),f)
  audit(False)
 os.umask(0o022);r.transaction(paths,saved,undo)
 try:
  audit(not undo)
  if not undo:
   for i,p in enumerate(old):need(fp(saved/str(i))==fp(p),'backup '+str(i))
 except BaseException:
  if not undo:r.transaction(paths,saved,True)
  raise
 print('R56 EFI and services verified')
action,=sys.argv[1:]
if action=='verify':check(True);print('R56 disk services verified');sys.exit()
if action=='preflight':check(False);health();print('R56 ready');sys.exit()
need(os.geteuid()==0 and action in ('install','undo'),'admin')
with open('/var/root/.xy28.lock','a') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);b.BACK=B;b.apply=apply56;b.main('undo-r56' if action=='undo' else action)
