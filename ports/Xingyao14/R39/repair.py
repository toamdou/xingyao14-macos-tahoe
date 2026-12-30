from pathlib import Path as P
import sys,os,hashlib,subprocess as sp,stat,fcntl,tempfile,shutil
D=P(__file__).resolve().parent;root=D.parent;G=P('/Users/Shared/gpu');B=P('/var/root/Xingyao-R39');os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(v,msg):
 if not v:raise RuntimeError(str(msg))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(*args):return sp.check_output(args,text=True,stderr=sp.DEVNULL).strip()
for v,d in [('R28','f4d8791a8b29fb6bb9cd7f42c5689702309a56cdc4028e7cab60c8d215954173'),('R37','05c275f15eaa8314762e56d72ec454b4282c57ec56efc6f63cf4a4af648e0f63'),('R39',None)]:
 if d:need(sha(root/v/'SHA256SUMS')==d,v)
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=root/v,check=True,stdout=sp.DEVNULL)
sys.path.insert(0,str(root/'R28'));import upgrade as u
old='C23E3623-64D4-355A-9F49-501E7452E314';new='159C29D5-A236-3076-ADA5-17262DFB9531'
names=['bringup5.sh','vcnup/recover_vcn.sh','r18-power.sh','ctl/r20-sleep','phx-native-windowserver','phx-native-off','phxboot-off']
paths=[(G/n,D/P(n).name) for n in names]
def verify(active):
 for i,(dst,src) in enumerate(paths):
  if i<3:
   base=root/('R32' if i==2 else 'R28')/'payload'/src.name
   need(base.read_text().count(old)==1 and src.read_text()==base.read_text().replace(old,new),'UUID only')
   need(u.fingerprint(dst)==u.fingerprint(src if active else base),dst);need(os.access(dst,os.X_OK),dst);sp.run(['bash','-n',dst],check=True)
  elif i==3:need(dst.read_bytes()==(b'safe\n' if active else b'board\n'),dst)
  elif (i==4)==active:need(dst.is_file() and dst.stat().st_size==0,dst)
  else:need(not os.path.lexists(dst),dst)
  if dst.exists():need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022,dst)
 for n in ('zcperm-disable','zerocopy-off'):need((G/n).is_file(),n)
 need(sha(G/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 need(sha(G/'full.sh')=='5211eefd981e4f6a17e4c06ce8e1ef4095e86be14a1ab8209715da9afa3c13a7','full')
 need(sha(u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
 need(not (D/'phx-native-off').exists() and not (D/'phxboot-off').exists(),'unexpected source')
def preflight():
 verify(False)
 for d in (G,G/'ctl',G/'vcnup'):
  st=d.lstat();need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,d)
 k=root/'R36/bringup/build/PhxBringup.kext';u.signed(k);bin=k/'Contents/MacOS/PhxBringup'
 need(sha(bin)=='6b387cebba34190630dfedacd55a503a0bc9b40e3854e4cecea73206818f4c70' and new in read('dwarfdump','--uuid',bin),'kext')
 loaded=read('kmutil','showloaded').upper();need(all(x in loaded for x in (new,'6112220E-557B-3727-AB8F-9A140B8F3BCE','F0FD71ED-8E12-30C7-BAD1-664D12FC0900','6E422A6A-453C-32FE-9F42-2FFD91CDA46A')),'loaded drivers')
 need(read('sysctl','-n','debug.phx_hang_kills','debug.phxfb_zc_faults','debug.phxfb_zerocopy','debug.phx_pm_state').split()==['0','0','0','1'],'fault')
 need('gfx(r=0 ' in read('sysctl','-n','debug.phx_ring_diag'),'active ring')
 need(not any(P(p).exists() for p in ['/var/db/phxboot.pending','/var/db/vcnboot.pending','/var/run/xy101.ready']),'boot active')
 status=P('/var/log/xingyao-gpu-status.txt');need(status.read_text().startswith('FAIL: GPU bring-up failed.'),'unrelated failure')
 for n in names[-2:]:need(abs((G/n).stat().st_mtime-status.stat().st_mtime)<2,n)
 need('xyphx=74' in read('sysctl','-n','kern.bootargs').split(),'profile')
 # Execute only the read-only layout checks. Never source the hardware sequence.
 for p,expected in [(G/'bringup5.sh',1),(D/'bringup5.sh',0)]:
  text=p.read_text();part=text[:text.index('# Fixed MC high word')];need(not any(x.strip().startswith('P ') for x in part.splitlines()) and 'wreg' not in part and 'kmutil showloaded' in part,'unsafe prefix')
  need(sp.run(['/bin/bash','-s'],input=part,text=True).returncode==expected,p)
 print('Original rejected, corrected B85 preflight passed')
def test():
 preflight()
 with tempfile.TemporaryDirectory(dir=D/'tmp') as tmp:
  t=P(tmp);mock=[(t/dst.name,src) for dst,src in paths]
  for (dst,src),(real,_) in zip(mock,paths):
   if real.exists():u.base.copy(real,dst)
  def check(on):
   for (p,src),(real,_) in zip(mock,paths):need(u.fingerprint(p)==u.fingerprint(src if on else real),p)
  for i in range(len(mock)):
   orig=u.base.replace
   def fail(dst,src):
    if src==mock[i][1]:raise OSError('injected')
    orig(dst,src)
   u.base.replace=fail
   try:u.transaction(mock,t/str(i),False)
   except OSError as e:need(str(e)=='injected',e)
   else:raise RuntimeError('fault missed')
   finally:u.base.replace=orig
   check(False)
  u.transaction(mock,t/'all',False);check(True);u.transaction(mock,t/'all',True);check(False);print('7 faults, install and rollback passed')
if __name__=='__main__':
 action,=sys.argv[1:]
 if action=='test':test();sys.exit()
 if action=='verify':verify(True);print('R39 staged');sys.exit()
 need(os.geteuid()==0 and action in ('install','undo'),'admin')
 with open('/var/root/.xy28.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if action=='undo':verify(True);u.transaction(paths,B/'changes',True);verify(False);sys.exit()
  preflight();B.mkdir(mode=0o700);saved=B/'changes'
  for n in ('phxboot.log','xingyao-gpu-status.txt','xingyao-power.log'):shutil.copyfile(P('/var/log')/n,B/n)
  u.transaction(paths,saved,False)
  try:
   verify(True)
   for i in (0,1,2):need((saved/str(i)).read_text().replace(old,new)==paths[i][0].read_text(),'backup')
   need((saved/'3').read_bytes()==b'board\n' and all((saved/str(i)).read_bytes()==b'' for i in [5,6]),'flags backup')
  except BaseException:u.transaction(paths,saved,True);raise
  print('R39 backup verified, no live rebind or reboot')
