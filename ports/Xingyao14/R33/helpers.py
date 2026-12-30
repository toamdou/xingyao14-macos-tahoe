#!/usr/bin/python3 -IB
"""Inspect GPU bundle mappings once. Never dump process arguments or open media names."""
import subprocess as sp,os,sys,signal,time
from pathlib import Path as P
services={'com.apple.WebKit.GPU','VTDecoderXPCService','VTEncoderXPCService','iconservicesagent'}
base=P('/Library/GPUBundles')
files={n:base/(n+'.bundle')/'Contents/MacOS'/n for n in ('NVMTLDriver','PhxVADriver','AMDRadeonVADriver2')}
def snapshot():
 out=sp.check_output(['/bin/ps','-axo','pid=,uid=,comm='],text=True)
 return {int(pid):(int(uid),cmd) for line in out.splitlines() if len(line.split(None,2))==3 for pid,uid,cmd in [line.split(None,2)] if P(cmd).name in services and cmd.startswith('/System/')}
def classify(pid):
 proc=sp.run(['/usr/sbin/lsof','-nP','-a','-d','txt','-p',str(pid),'-Fin'],capture_output=True,text=True,timeout=10)
 if proc.returncode:return 'unavailable'
 ino=None;result='no GPU bundle mapped'
 for item in proc.stdout.splitlines():
  if item.startswith('i'):ino=item[1:];continue
  if not item.startswith('n'):continue
  path=P(item[1:]);file=files.get(path.name)
  if file is None:continue
  if not file.is_file():return 'unavailable'
  parent=file.resolve().parents[3]
  if path.parent.name=='MacOS' and path.parents[1].name=='Contents' and ino and str(file.stat().st_ino)!=ino:
   bundle=path.parents[2]
   if bundle.name=='old' and bundle.parent.name.startswith('.xy13-') and bundle.parent.parent==parent:return 'old path'
   if bundle.name.startswith(file.name+'.bundle.old.') and bundle.parent==parent:return 'old path'
  if path.parent.name!='MacOS' or path.parent.parent.name!='Contents':continue
  if not ino or not file.is_file():return 'unavailable'
  if path.resolve()==file.resolve() and str(file.stat().st_ino)!=ino:return 'old inode'
  if path.resolve()!=file.resolve():return 'other path'
  result='current'
 return result
def idle():
 def val(key):return sp.check_output(['/usr/sbin/sysctl','-n','debug.'+key],text=True).strip()
 if val('phx_hang_kills')!='0' or val('nvaccel_iop_fail')!='0' or val('phxfb_bl_dark')!='0':return False
 a=val('phxvcn_stat');time.sleep(2)
 return a.startswith('vcn 1 stuck 0 ') and 'lost fences 0 ' in a and a==val('phxvcn_stat')
def main():
 if sys.argv[1:] not in ([],['--refresh-stale']):raise SystemExit('helpers.py [--refresh-stale]')
 if os.geteuid()==0:raise SystemExit('Run from the desktop account')
 pending=[]
 for pid,(uid,cmd) in snapshot().items():
  if uid!=os.getuid():continue
  status=classify(pid);print(P(cmd).name,status)
  if status in ('old path','old inode'):pending.append((pid,uid,cmd))
 if not pending or len(sys.argv)==1:return
 if not idle():raise SystemExit('Busy or unhealthy GPU, deferred')
 for pid,uid,cmd in pending:
  if snapshot().get(pid)==(uid,cmd) and classify(pid) in ('old path','old inode'):
   os.kill(pid,signal.SIGTERM);print('requested restart',P(cmd).name)
if __name__=='__main__':main()
