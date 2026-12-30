"""One non-interactive regression sequence after the R32 boot audit succeeds."""
from pathlib import Path as P
import os,sys,subprocess as sp,signal,re
src=P(__file__).resolve().parent;root=src.parents[3];h=root/'R28';g=P('/Users/Shared/gpu')
os.chdir(h);os.umask(0o077);os.environ.update(TMPDIR=str(h/'tmp'),PATH='/usr/bin:/bin:/usr/sbin:/sbin')
def read(*args):return sp.check_output(args,text=True).strip()
def guard():
 if any(p.exists() for p in (g/'phxboot-off',g/'vcnup/off',P('/var/db/phxboot.pending'),P('/var/db/vcnboot.pending'))):raise RuntimeError('boot guard')
 if read('sysctl','-n','debug.phx_hang_kills','debug.nvaccel_iop_fail','debug.phxfb_zc_faults','debug.phx_pm_state','debug.phxfb_bl_dark').split()!=['0','0','0','1','0']:raise RuntimeError('display or GPU unavailable')
 s=read('sysctl','-n','debug.phxvcn_stat')
 if not s.startswith('vcn 1 stuck 0 ') or 'lost fences 0 ' not in s:raise RuntimeError('VCN guard')
 batt=read('pmset','-g','batt');pct=re.search(r'(\d+)%',batt)
 if 'AC Power' not in batt and (not pct or int(pct[1])<25):raise RuntimeError('low battery')
 if int(read('sysctl','-n','debug.phx_pm_soc_temp'))>=8500:raise RuntimeError('thermal guard')
 if len(list((h/'tests').glob('test_v*')))!=13:raise RuntimeError('missing Metal tests')
def run(cmd):
 guard();print('Starting',cmd,flush=True)
 with sp.Popen(cmd,start_new_session=True) as p:
  try:rc=p.wait(timeout=420)
  except sp.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);raise
  if rc:raise RuntimeError(cmd)
 guard()
if __name__=='__main__':
 guard()
 if sys.argv[1:]==['--check']:print('health check passed');sys.exit()
 if sys.argv[1:]!=['--run']:sys.exit(64)
 py=['/usr/bin/python3','-IB']
 audit='R32' if (g/'xywake').read_bytes()==(root/'R32/payload/xywake').read_bytes() else 'R33'
 if audit=='R33':
  for version in ('R34','R35'):
   daemon=root/version/'phxcppcd.sh'
   if daemon.is_file() and (g/'phxcppcd.sh').read_bytes()==daemon.read_bytes():
    audit=version
    run(py+[src.parent/'R34/live.py'])
    break
 if audit=='R35' and (root/'R36/zcperm.sh').is_file() and (g/'zcperm.sh').read_bytes()==(root/'R36/zcperm.sh').read_bytes():
  audit='R37' if sp.run(['sysctl','-n','debug.xy36_dpm_reads'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0 else 'R36'
  sys.path.insert(0,str(src.parent/'R36'))
  import gpu
  before=gpu.sample()
 for cmd in (py+[root/audit/'audit.py'],py+[src/'panel.py'],py+[src/'helpers.py'],py+['regression.py'],['/bin/bash','extra-metal.sh'],['/bin/bash','media.sh'],py+[src/'video.py','--codecs'],py+[src/'vp9.py'],py+[src/'events.py']):run(cmd)
 if audit in ('R36','R37'):print('GPU result',gpu.report(before,gpu.sample()),flush=True)
 print(audit,'postboot regression complete')
