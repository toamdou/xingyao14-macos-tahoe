from pathlib import Path as P
import os,sys,subprocess as sp,plistlib,shutil,time
h=P(__file__).resolve().parent;name='local.xingyao.r23observe';domain='gui/'+str(os.getuid());path=P.home()/'Library/LaunchAgents'/(name+'.plist')
config={'Label':name,'ProgramArguments':[str(h/'observe'),str(h/'events.txt')],'RunAtLoad':True,'ProcessType':'Background'}
def run(*a):sp.run(['launchctl',*a],check=True)
if path.exists():
 if plistlib.loads(path.read_bytes())!=config:raise SystemExit('unexpected agent')
 shutil.copy2(path,h/('observer-backup-'+str(time.time_ns())+'.plist'))
if sys.argv[1]=='undo':
 run('bootout',domain+'/'+name);path.unlink();sys.exit()
if sys.argv[1]!='install':sys.exit(2)
if not path.exists():
 with path.open('xb') as out:plistlib.dump(config,out)
sp.run(['launchctl','bootout',domain+'/'+name],stderr=sp.DEVNULL)
try:run('bootstrap',domain,str(path))
except BaseException:
 run('submit','-l',name,'--',*config['ProgramArguments']);raise
