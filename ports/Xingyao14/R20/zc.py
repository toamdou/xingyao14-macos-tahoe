import sys,os,time,shutil,subprocess as sp
from pathlib import Path as P
h=P(__file__).resolve().parent;sys.path.insert(0,str(h/'package'));import manage as m
G=m.G;f=G/'zcperm.sh';flag=G/'zcperm-disable';b=P('/var/root/Xingyao-R20-ZC');j='system/local.xingyao.zcperm';candidate=h/'zcperm.sh'
def old():
 m.check(m.sha(b/'zcperm.sh')=='6c7d86da69e22a3948be8441ef0b3b229e66b0788f1dffda33f619ed5a16566f','backup');flag.touch();sp.run(['launchctl','kill','SIGTERM',j]);time.sleep(2);m.pol.put(f,(b/'zcperm.sh').read_bytes());f.chmod(0o755)
if sys.argv[1]=='undo':
 m.check(m.sha(f)==m.sha(candidate),'changed');shutil.copy(f,b/'r20.sh');old();b.rename(b.with_name(b.name+str(time.time_ns())));sys.exit()
m.platform();m.verify();m.run('bash','-n',candidate)
if m.sha(f)==m.sha(candidate):sys.exit()
m.check(m.sha(f)=='6c7d86da69e22a3948be8441ef0b3b229e66b0788f1dffda33f619ed5a16566f','baseline')
m.check(flag.exists() and not flag.is_symlink() and int(flag.stat().st_mtime)==1798536717 and m.val('phxfb_zerocopy')=='0' and m.val('phxfb_zc_faults')=='0' and not P('/var/run/xy101.trial').exists(),'manual override or guard')
b.mkdir(mode=0o700);shutil.copy(f,b/f.name);shutil.copy(flag,b/flag.name);os.sync()
try:
 m.pol.put(f,candidate.read_bytes());f.chmod(0o755);flag.unlink();m.run('launchctl','kickstart',j);time.sleep(4);m.check(m.val('phxfb_zerocopy')=='1' and m.val('phxfb_zc_faults')=='0','enable');print('PASS zero copy')
except BaseException:old();raise
