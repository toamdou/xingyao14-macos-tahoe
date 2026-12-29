from pathlib import Path as P
import sys,os,shutil,time,subprocess as sp,json
H=P(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'R20/package'));import manage as m
if "CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36" in m.read("kmutil","showloaded").upper():m.IDS[1]="CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36"
G=m.G;B=P('/var/root/Xingyao-R23');Z=G/'zcperm.sh';F=G/'zcperm-disable';V=G/'vcnup/off';A=m.A
J='system/local.xingyao.zcperm';M='system/local.vcnboot'
def wait(fn,sec):
 for _ in range(sec):
  if fn():return True
  time.sleep(1)
 return fn()
def running(j):
 return 'state = running' in sp.run(['launchctl','print',j],capture_output=True,text=True).stdout
def write(p,src):
 m.pol.put(p,src.read_bytes());p.chmod(0o755);m.check(m.sha(src)==m.sha(p),p)
def check():
 m.platform();m.check(m.files(A)==m.files(H/A.name),'app');m.check(m.sha(Z)==m.sha(H/'zcperm.sh') and m.sha(m.D)==m.sha(H/'power.sh'),'service')
 mode=(m.C/'r20-sleep').read_text().strip();m.check(m.mask()=={'board':['64','3','0'],'media':['0','3','0'],'safe':['0']*3}.get(mode) and running(m.J),'policy')
 print('Power',m.mask(),'ZC',m.val('phxfb_zerocopy'),'VCN',m.val('phxvcn'),'MMVM',m.val('phxmmvm'))
def restore():
 m.check(m.files(B/'before.app')==m.files(m.H/A.name) and m.sha(B/Z.name)==m.sha(H.parent/'R20/zcperm.sh') and m.sha(B/m.D.name)==m.sha(m.H/'power.sh'),'rollback checksums')
 if running(J):
  m.run('launchctl','kill','SIGTERM',J);m.check(wait(lambda:not running(J),12),'zero copy still active')
 m.stop();write(Z,B/Z.name);write(m.D,B/m.D.name);m.swap(B/'before.app',A)
 for flag in [F,V]:
  if not flag.exists():shutil.copy2(B/flag.name,flag)
 m.start();B.rename(B.with_name(B.name+'-restored-'+str(time.time_ns())))
def media():
 # Only use the normal repair request after a clean boot, never reset an active engine.
 stat=m.val('phxvcn_stat');m.check(stat.startswith('vcn 0 stuck 0 ') and 'submits 0;' in stat and 'UVD_POWER_STATUS 0xffffffff' in stat,'VCN already used')
 m.check(not running(M) and not (G/'repair-media').exists() and not P('/Library/GPUBundles/phxva-off').exists() and (m.C/'vcn').read_text().strip()=='full','media guarded')
 m.check(m.sha(G/'xy-media.sh')=='0b75f9d889b68409f79056374dcaa5947fb085307ec681f7aaa717032e8084a1','media script')
 m.run('/bin/bash',G/'vcnup/vcn_up.sh','--check')
 m.check(int(V.stat().st_mtime)==1798538160,'new media guard');(G/'repair-media').touch(exist_ok=False);V.unlink()
 try:
  m.run('launchctl','kickstart',M)
  m.check(wait(lambda:V.exists() or (m.val('phxvcn')=='1' and m.val('phxmmvm')=='1' and not P('/var/db/vcnboot.pending').exists()),45) and not V.exists(),'media recovery failed')
 except BaseException:
  V.touch();(G/'repair-media').unlink(missing_ok=True);raise
def install():
 m.platform();m.check(m.files(A)==m.files(m.H/A.name) and m.sha(Z)==m.sha(H.parent/'R20/zcperm.sh') and m.sha(m.D)==m.sha(m.H/'power.sh'),'R20 baseline')
 m.check(not running(J) and not P('/var/run/xy101.trial').exists() and m.val('phxfb_zerocopy')=='0' and m.val('phxfb_zc_faults')=='0','zc busy')
 for flag,ts in [(F,1798538150),(V,1798538160)]:m.check(not flag.is_symlink() and int(flag.stat().st_mtime)==ts and flag.stat().st_size==0,'user or new guard')
 for p in [Z,m.D,H/'zcperm.sh',H/'power.sh']:m.run('bash','-n',p)
 m.run('codesign','--verify','--strict',H/A.name);m.snapshot(B)
 for p in [Z,F,V]:shutil.copy2(p,B/p.name)
 os.sync()
 try:
  m.stop();write(m.D,H/'power.sh');write(Z,H/'zcperm.sh');m.swap(H/A.name,A);m.start()
  m.check(wait(lambda:m.mask()==['64','3','0'],15),'power readback');check()
 except BaseException:restore();raise
 try:media()
 except Exception as e:print('VCN protection:',e)
 if not P('/var/db/vcnboot.pending').exists() and int(F.stat().st_mtime)==1798538150:
  m.platform();F.unlink()
  try:
   m.run('launchctl','kickstart',J);m.check(wait(lambda:m.val('phxfb_zerocopy')=='1' and running(J),12),'ZC not ready')
  except BaseException:F.touch();raise
 check()
if __name__=='__main__':
 os.umask(0o022);action=sys.argv[1]
 if action=='check':check()
 elif action=='install':install()
 elif action=='undo':
  m.check(m.files(A)==m.files(H/A.name) and m.sha(Z)==m.sha(H/'zcperm.sh') and m.sha(m.D)==m.sha(H/'power.sh'),'payload changed');m.snapshot(B/'pre-undo');shutil.copy2(Z,B/'pre-undo'/Z.name);restore()
 else:sys.exit(2)
