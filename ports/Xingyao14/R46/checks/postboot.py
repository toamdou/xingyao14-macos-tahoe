"""One-shot, user-session readback after the next boot. No power requests."""
from pathlib import Path as P
import os,sys,plistlib,subprocess as sp,time
here=P(__file__).resolve().parent.parent/'R28'
os.chdir(here);os.umask(0o077)
label='local.xingyao.r44audit';agent=P.home()/'Library/LaunchAgents'/(label+'.plist')
def read(*args):return sp.check_output(args,text=True).strip()
def boot():return read('/usr/sbin/sysctl','-n','kern.bootsessionuuid')
if sys.argv[1:] == ['--prepare']:
 with agent.open('xb') as f:plistlib.dump(dict(Label=label,ProgramArguments=['/usr/bin/python3','-IB',str(here.parent/'R44/postboot.py'),boot()],RunAtLoad=True,ProcessType='Background'),f)
 sys.exit()
if len(sys.argv)!=2 or boot()==sys.argv[1]:sys.exit()
with (here.parent/'R44/tmp/next-boot.log').open('x') as f:
 if agent.exists() and plistlib.loads(agent.read_bytes()).get('ProgramArguments')==['/usr/bin/python3','-IB',str(here.parent/'R44/postboot.py'),sys.argv[1]]:agent.unlink()
 print(time.ctime(),file=f,flush=True)
 time.sleep(100)
 for _ in range(60):
  ready=P('/var/run/xy101.ready')
  if ready.exists() and ready.read_text().strip()==read('/usr/bin/pgrep','-x','WindowServer').splitlines()[0]+' '+boot() and not any(P(x).exists() for x in ['/var/db/phxboot.pending','/var/db/vcnboot.pending','/Users/Shared/gpu/phxboot-off']):break
  time.sleep(5)
 else:print('startup guard not ready',file=f);sys.exit(1)
 try:
  rc=sp.run(['/usr/bin/python3','-IB',here.parent/'Xingyao/ports/Xingyao14/R45/power.py'],stdout=f,stderr=sp.STDOUT,timeout=35).returncode
  print('R45 power sample',rc,file=f,flush=True)
 except sp.TimeoutExpired:print('R45 sample timeout',file=f,flush=True)
 audit='../R44/audit.py'
 for script in [audit,'wake-trace.py']:
  rc=sp.run(['/usr/bin/python3','-IB',script],stdout=f,stderr=sp.STDOUT,timeout=90).returncode
  print(script,rc,file=f,flush=True)
  if script==audit:audit_success=(rc==0)
 if audit_success and audit in ('../R32/audit.py','../R33/audit.py','../R34/audit.py','../R35/audit.py','../R36/audit.py','../R44/audit.py'):
  suite=here.parent/'Xingyao/ports/Xingyao14/R33/after.py'
  rc=sp.run(['/usr/bin/python3','-IB',suite,'--run'],stdout=f,stderr=sp.STDOUT).returncode
  print('R33 regression',rc,file=f,flush=True)
 else:print('R33 skipped, R32 not confirmed',file=f,flush=True)
