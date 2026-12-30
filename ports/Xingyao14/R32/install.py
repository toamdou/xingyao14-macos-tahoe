import sys,os,subprocess as sp,hashlib,plistlib,fcntl,json,shutil,tempfile,stat
from pathlib import Path as P
here=P(__file__).resolve().parent;old=here.parent/'R28';payload=here/'payload';back=P('/var/root/Xingyao-R32')
os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C');os.umask(0o077)
def need(x,msg):
 if not x:raise RuntimeError(str(msg))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(*a):return sp.check_output(a,text=True).strip()
need(sha(old/'SHA256SUMS')=='f4d8791a8b29fb6bb9cd7f42c5689702309a56cdc4028e7cab60c8d215954173','R28 seal')
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=old,stdout=sp.DEVNULL,check=True)
sys.path.insert(0,str(old));import upgrade as u
from base import transaction,fingerprint as fp,GPU
names='xy-wifi-wake hdmi/xy-hdmi-idle hdmi/dp-on.sh hdmi/hdmid.sh pmwatch.sh cycles.sh xyctl phxcppcd.sh r18-power.sh xywake'.split()
def layout(g,oc):
 a=[(g/n,payload/P(n).name) for n in names]
 for dst,src in [('XY74Idle','PhxS0ix'),('XY74Panel','XY74Panel')]:a.append((oc/'Kexts'/(dst+'.kext'),payload/(src+'.kext')))
 return a
def before(src):
 if src.name=='dp-on.sh':return 'df501a9b35baa4832c0f59e284cd191efd04c93ecbfe454cbd920b8d74fdd195'
 return fp(old/'payload'/src.name) if src.name in ('PhxS0ix.kext','XY74Panel.kext','phxcppcd.sh','r18-power.sh','hdmid.sh','xywake') else None
def validate(p):
 if p.suffix=='.sh':sp.run(['bash','-n',p],check=True)
 elif p.name=='xyctl':compile(p.read_text(),str(p),'exec')
 else:u.signed(p)
def check(paths,installed):
 for dst,src in paths:
  need(not dst.is_symlink() and fp(dst)==(fp(src) if installed else before(src)),dst)
  if installed:validate(dst)
def preflight(installed=False):
 need(sha(GPU/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 need(sha(u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
 need(fp(u.r.ACC)==fp(old/'payload/PhxAccel.kext'),'PhxAccel')
 for d in [GPU,GPU/'hdmi',GPU/'ctl']:
  st=d.lstat();need(stat.S_ISDIR(st.st_mode) and not st.st_uid and not st.st_mode&0o022,d)
 for f in ('phxboot-off','xywake-off','r18-power-off','hdmi/xy-hdmi-verified','hdmi/xy-dp-verified','hdmi/xy-dp2-verified','/var/db/phxboot.pending','/var/db/vcnboot.pending'):need(not os.path.lexists(GPU/f),f)
 for key,v in dict(phx_hang_kills=0,nvaccel_iop_fail=0,phxfb_zc_faults=0,phx_pm_state=1,phxmmvm=1,phxvcn=1,phxs0ix_ready=1,phxs0ix_cbase=1043).items():need(read('sysctl','-n','debug.'+key)==str(v),key)
 need(read(old/'tmp/topology')==(old/'topology.txt').read_text().strip(),'topology')
 need(read('pmset','-g','batt').find('AC Power')>=0 or int(read('pmset','-g','batt').split('%')[0].split()[-1])>=50,'battery')
 paths=layout(GPU,P('offline'));check(paths[:-2],installed)
 for dst,src in paths:validate(src)
 print('runtime preflight passed')
def wifi_variant(raw):
 obj=plistlib.loads(raw)
 args=obj['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']
 flag='-itlawdlnocoexmulti'
 need(flag not in args['boot-args'].split(),'duplicate channel test')
 args['boot-args']+=' '+flag
 return plistlib.dumps(obj,sort_keys=False)
def verify_config(cfg):
 digest=sha(cfg)
 if digest!=u.cfgsha:
  base=cfg.with_name('config.before-wifi149.plist')
  need(base.is_file() and not base.is_symlink() and sha(base)==u.cfgsha,'wifi backup mismatch')
  need(cfg.read_bytes()==wifi_variant(base.read_bytes()),'unexpected config change')
  print('Verified single AWDL flag against exact R28 backup')
 return digest
def apply(oc,gpu,backup,action,tmp):
 cfg=oc/'config.plist';paths=layout(gpu,oc);saved=back/'changes'
 expected=verify_config(cfg);sp.run([old/'ocvalidate',cfg],check=True)
 if action=='undo-r32':
  transaction(paths,saved,True);check(paths,False);return
 install=action=='install';need(install or action=='verify',action)
 preflight(not install);check(paths,not install)
 if install:
  need(not saved.exists(),'already installed');back.mkdir(mode=0o700,exist_ok=True)
  for dst,src in paths[-2:]:
   a,b=[plistlib.loads((k/'Contents/Info.plist').read_bytes()) for k in (dst,src)]
   for key in ('CFBundleIdentifier','IOKitPersonalities','CFBundleExecutable','OSBundleLibraries'):need(a[key]==b[key],key)
  with tempfile.NamedTemporaryFile(dir=back,suffix='.tar',delete=False) as f:
   sp.run(['tar','-cf',f.name,'-C',oc.parent.parent,'EFI'],check=True)
   for p in [cfg]+[next((k/'Contents/MacOS').glob('*')) for k,_ in paths[-2:]]:need(sp.check_output(['tar','-xOf',f.name,p.relative_to(oc.parent.parent)])==p.read_bytes(),p)
  need(sha(cfg)==expected,'config drift');check(paths,False);transaction(paths,saved,False)
 try:
  check(paths,True);need(sha(cfg)==expected,'config drift')
  for i,(dst,src) in enumerate(paths):need(fp(saved/str(i))==before(src),dst)
  print('R32 verified',len(paths))
 except BaseException:
  if install:transaction(paths,saved,True)
  raise
def test():
 with tempfile.TemporaryDirectory(dir=here/'tmp') as t:
  d=P(t);g=d/'gpu';oc=d/'OC';paths=layout(g,oc)
  for dst,src in paths:
   dst.parent.mkdir(parents=True,exist_ok=True)
   if before(src):u.base.copy(GPU/'hdmi/dp-on.sh' if src.name=='dp-on.sh' else old/'payload'/src.name,dst)
  cfg=oc/'config.plist';base=oc/'config.before-wifi149.plist';prior=u.cfgsha
  base.write_bytes(plistlib.dumps({'NVRAM':{'Add':{'7C436110-AB2A-4BBB-A880-FE41995C9F82':{'boot-args':'xyphx=74 -phxfbon'}}}}))
  try:
   u.cfgsha=sha(base);cfg.write_bytes(base.read_bytes());verify_config(cfg)
   approved=wifi_variant(base.read_bytes());cfg.write_bytes(approved);verify_config(cfg)
   for changed in (approved.replace(b'-phxfbon',b'-phxfboff'),approved.replace(b'xyphx=74',b'xyphx=73'),approved+b' '):
    cfg.write_bytes(changed)
    try:verify_config(cfg)
    except RuntimeError:continue
    raise RuntimeError('config drift accepted')
  finally:u.cfgsha=prior
  original=u.base.replace
  for idx in range(len(paths)):
   def fail(dst,src):
    if src==paths[idx][1]:raise OSError('injected')
    original(dst,src)
   u.base.replace=fail
   try:transaction(paths,d/str(idx),False)
   except OSError as e:need(str(e)=='injected',e)
   else:raise RuntimeError('missed fault')
   finally:u.base.replace=original
   check(paths,False)
  transaction(paths,d/'all',False);check(paths,True);transaction(paths,d/'all',True);check(paths,False)
  print('12 faults and full rollback passed')
if __name__=='__main__':
 action,=sys.argv[1:]
 if action=='test':preflight();test();sys.exit()
 if action=='runtime':check(layout(GPU,P('offline'))[:-2],True);sys.exit()
 need(action in ('install','verify','undo') and os.geteuid()==0,'administrator required')
 u.base.apply=apply;u.base.BACK=back
 with open('/var/root/.xy28.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);u.base.main('undo-r32' if action=='undo' else action)
