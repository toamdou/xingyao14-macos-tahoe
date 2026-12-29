import ctypes,hashlib,json,os,shutil,subprocess as sp,sys,tempfile,time,re
from pathlib import Path as P
H=P(__file__).resolve().parent
sys.path.insert(0,str(H));import policy as pol
G=pol.G;C=pol.C;B=P('/var/root/Xingyao-R20');A=P('/Applications/XingyaoControlCenter.app');exe='Contents/MacOS/XingyaoControlCenter'
J='system/local.xingyao.r18power';PL=P('/Library/LaunchDaemons/local.xingyao.r18power.plist');D=G/'r18-power.sh';Y=G/'r20-policy.py'
CTL=['cppc-mode','cppc-boost','clpc','choose-cpu','xy101-profile','gpu-cap','gfxoff','idle-cstate','r20-sleep']
IDS=['EB116903-E304-346F-A370-02EAB941E03B','7E490B0E-4D6C-35C9-9A13-DA950F0022E4','A5CDB962-978A-3C2E-AE39-0F8E741369BF','E8BF8B59-7582-4F4D-80B5-F98707239585','DC01E5A8-63C1-35D0-A58B-9CA0114A22F9']
def check(ok,msg):
 if not ok:raise RuntimeError(str(msg))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(*cmd):sp.run(cmd,check=True)
def read(*cmd):return sp.check_output(cmd,text=True,stderr=sp.DEVNULL).strip()
def val(k):return read('sysctl','-n','debug.'+k)
def files(d):
 paths=list(d.rglob('*'));check(not any(p.is_symlink() for p in paths),'bundle link');return {str(p.relative_to(d)):sha(p) for p in paths if p.is_file()}
def platform():
 check(read('sw_vers','-buildVersion')=='25G5511c','OS changed: audit before install')
 loaded=read('kmutil','showloaded').upper()
 for id in IDS:check(id in loaded,id)
 for f,h in [(G/'phxboot.sh','84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c'),(G/'phxcppcd.sh','a6ae2746ec430f1ffc74de37088016f0c810adc79a31bdd5a56870d0e1f8e780'),(P('/Library/KernelCollections/AuxiliaryKernelExtensions.kc'),'5378f145b3fe9ab333c3ee6414bab3082b0021ca28d3b313d8f71560133d38f4'),(P('/Library/GPUBundles/NVMTLDriver.bundle/Contents/MacOS/NVMTLDriver'),'660ed0de12fd0093049f44908197e296c96f85f48bd2a21c3c9cf95137e9cab0')]:check(sha(f)==h,f)
 for p in [C,G]:check(not p.is_symlink() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,p)
 for p in [A,D,Y,PL]+[C/n for n in CTL]:check(not p.is_symlink(),p)
 check(not any(p.exists() for p in [G/'r18-power-off',G/'phxboot-off',C/'r15-static',P('/var/db/phxboot.pending'),P('/var/db/vcnboot.pending')]),'guard')
 check([val(k) for k in ['phxs0ix_ready','phxs0ix_cbase','phxs0ix_gpe_mask','phxs0ix_gpio_wake','phxs0ix_rsmu_auto','phx_hang_kills','nvaccel_iop_fail']]==['1','1043','2048','1','0','0','0'],'board state')
 run('codesign','--verify','--strict',A)
def mask():return [val(k) for k in ['phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3']]
def stop():
 if sp.run(['launchctl','print',J],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0:run('launchctl','bootout',J)
 for _ in range(15):
  if sp.run(['pgrep','-f','^/bin/bash /Users/Shared/gpu/r18-power[.]sh$'],stdout=sp.DEVNULL).returncode==1:
   check(sp.run(['launchctl','print',J],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0,'service still registered')
   check(all(v in allowed for v,allowed in zip(mask(),[('0','64'),('0','3'),('0','1')])),'unexpected power ownership')
   for k in ['phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3']:
    if val(k)!='0':run('sysctl','-w','debug.'+k+'=0')
   check(mask()==['0']*3,'reset failed');return
  time.sleep(1)
 raise RuntimeError('power service has not released masks')
def start():run('launchctl','bootstrap','system',PL)
def swap(src,dst):
 with tempfile.TemporaryDirectory(dir=dst.parent) as td:
  new=P(td)/'XingyaoControlCenter.app';shutil.copytree(src,new,copy_function=shutil.copy);check(files(new)==files(src),'copy');run('codesign','--verify','--strict',new)
  check(ctypes.CDLL(None).renamex_np(os.fsencode(new),os.fsencode(dst),2)==0,'app swap')
def snapshot(dest):
 dest.mkdir(mode=0o700);shutil.copytree(A,dest/'before.app',copy_function=shutil.copy);check(files(A)==files(dest/'before.app'),'app backup')
 m={}
 for p in [D,Y]+[C/n for n in CTL]:
  if p.exists():
   f=dest/p.name;shutil.copy(p,f);check(sha(p)==sha(f),p);st=p.stat();m[p.name]=[sha(f),st.st_uid,st.st_gid,st.st_mode&511]
 (dest/'before.json').write_text(json.dumps(m));os.sync()
def restore(dest):
 m=json.loads((dest/'before.json').read_text());run('codesign','--verify','--strict',dest/'before.app')
 for n,row in m.items():check(sha(dest/n)==row[0],n)
 stop()
 for p in [D,Y]+[C/n for n in CTL]:
  if p.name not in m:pol.put(p,None);continue
  _,uid,gid,mode=m[p.name];pol.put(p,(dest/p.name).read_bytes());os.chown(p,uid,gid);p.chmod(mode)
 swap(dest/'before.app',A);start();os.sync()
def verify():
 mode=(C/'r20-sleep').read_text().strip()
 check(mask()=={'board':['64','3','1'],'media':['0','3','1'],'safe':['0']*3}.get(mode),'power mismatch')
 check(sha(D)==sha(H/'power.sh') and sha(Y)==sha(H/'policy.py') and files(A)==files(H/A.name),'installed payload differs')
 check('state = running' in read('launchctl','print',J),'service not running')
 print('CLPC',val('phxs0ix_clpc_stat').splitlines()[0]);print('power',mask(),val('phxs0ix_sleeps'),val('phxs0ix_s0i3_total_us'))
def install():
 if B.exists() and Y.exists():verify();return
 if B.exists():
  check(files(B/'before.app')==files(A) and sha(B/D.name)==sha(D),'incomplete backup')
  B.rename(B.with_name(B.name+'-interrupted-'+str(time.time_ns())))
 check(sha(D)=='088049370f9a55d6781c8c7d52f01c2458c6b4201c45cc0824905701d0b44098' and not Y.exists(),'power baseline')
 check(sha(A/exe)=='2c1c419cba3c7b9424590549af3cd75c71833cccb6e3a621086446bb4f3ab60b','app baseline')
 check(mask()==['64','3','1'],'unexpected masks')
 snapshot(B)
 try:
  stop();pol.put(D,(H/'power.sh').read_bytes());D.chmod(0o755);pol.put(Y,(H/'policy.py').read_bytes())
  pol.change(C,{**pol.plan('clpc','auto'),'r20-sleep':'board'})
  swap(H/A.name,A);start()
  for _ in range(35):
   if mask()==['64','3','1'] and val('phxs0ix_clpc')=='2' and val('phxs0ix_choose_cpu')=='2' and 'ready=16 ' in val('phxs0ix_clpc_stat'):break
   time.sleep(1)
  else:raise RuntimeError('dynamic CLPC or power not ready')
  verify();os.sync()
 except BaseException:
  restore(B);B.rename(B.with_name(B.name+'-failed-'+str(time.time_ns())));raise
if __name__=='__main__':
 os.umask(0o022);os.chdir(H);action=sys.argv[1];check(action in ('check','install','verify','undo'),'action')
 if action!='undo':
  run('shasum','-a','256','-c','SHA256SUMS');platform();run('codesign','--verify','--strict',H/A.name)
 if action=='install':install()
 elif action=='verify':verify()
 elif action=='undo':
  check(sha(D)==sha(H/'power.sh') and sha(Y)==sha(H/'policy.py') and files(A)==files(H/A.name),'files changed after upgrade')
  dest=B.with_name(B.name+'-undo-'+str(time.time_ns()));snapshot(dest)
  try:restore(B)
  except BaseException:restore(dest);raise
  B.rename(B.with_name(B.name+'-restored-'+str(time.time_ns())))
 print('PASS',action)
