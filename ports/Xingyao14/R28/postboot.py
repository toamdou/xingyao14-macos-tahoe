"""One-shot, user-session readback after the next boot. No power requests."""
from pathlib import Path as P
import os,sys,plistlib,subprocess as sp,time
here=P(__file__).resolve().parent
os.chdir(here);os.umask(0o077)
label='local.xingyao.r28audit';agent=P.home()/'Library/LaunchAgents'/(label+'.plist')
def read(*args):return sp.check_output(args,text=True).strip()
def boot():return read('/usr/sbin/sysctl','-n','kern.bootsessionuuid')
if sys.argv[1:] == ['--prepare']:
 with agent.open('xb') as f:plistlib.dump(dict(Label=label,ProgramArguments=['/usr/bin/python3','-IB',str(here/'postboot.py'),boot()],RunAtLoad=True,ProcessType='Background'),f)
 sys.exit()
if len(sys.argv)!=2 or boot()==sys.argv[1]:sys.exit()
with (here/'tmp/next-boot.log').open('x') as f:
 if agent.exists() and plistlib.loads(agent.read_bytes()).get('ProgramArguments')==['/usr/bin/python3','-IB',str(here/'postboot.py'),sys.argv[1]]:agent.unlink()
 print(time.ctime(),file=f,flush=True)
 time.sleep(100)
 for _ in range(60):
  ready=P('/var/run/xy101.ready')
  if ready.exists() and ready.read_text().strip()==read('/usr/bin/pgrep','-x','WindowServer').splitlines()[0]+' '+boot() and not any(P(x).exists() for x in ['/var/db/phxboot.pending','/var/db/vcnboot.pending','/Users/Shared/gpu/phxboot-off']):break
  time.sleep(5)
 else:print('startup guard not ready',file=f);sys.exit(1)
 for script in ['audit.py','wake-trace.py']:
  rc=sp.run(['/usr/bin/python3','-IB',script],stdout=f,stderr=sp.STDOUT,timeout=90).returncode
  print(script,rc,file=f,flush=True)
