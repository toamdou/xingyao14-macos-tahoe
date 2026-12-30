import os,plistlib,subprocess as sp,sys
from pathlib import Path as P
src=P(__file__).resolve().parent;d=src.parents[3]/'R39';exe=d/'edges';label='local.xingyao.r39edges';agent=P.home()/'Library/LaunchAgents'/(label+'.plist');domain='gui/'+str(os.getuid());os.umask(0o077)
config=dict(Label=label,ProgramArguments=[str(exe),str(d/'tmp/edges.log')],RunAtLoad=True,KeepAlive=False,ProcessType='Background')
if sys.argv[1:]==['undo']:
 assert plistlib.loads(agent.read_bytes())==config
 sp.run(['launchctl','bootout',domain+'/'+label]);agent.unlink();sys.exit()
assert not agent.exists() and not sys.argv[1:]
os.environ['TMPDIR']=str(d/'tmp')
sp.run(['clang','-Wall','-Werror','-fobjc-arc','-fblocks','-framework','AppKit',src/'edges.m','-o',exe],check=True)
sp.run(['codesign','-fs','-',exe],check=True)
with agent.open('xb') as f:plistlib.dump(config,f)
sp.run(['launchctl','bootstrap',domain,agent],check=True)
