import sys,tempfile,shutil
from pathlib import Path as P
sys.path.insert(0,str(P.cwd()/'payload'));import base
with tempfile.TemporaryDirectory(dir='tmp') as t:
 h=P(t);paths=[]
 sys.path.insert(0,str(P.cwd()));import upgrade
 for i,(_,source) in enumerate(upgrade.layout(P('offline'))):
  a=h/str(i);b=h/('new'+str(i));paths.append((a,b))
  if source.suffix in (".app",".kext",".bundle"):a.mkdir();b.mkdir();a=a/'bin';b=b/'bin'
  a.write_text('before');b.write_text('after')
 def same():assert all(base.fingerprint(a) in ['before',{'bin':'before'}] for a,b in paths)
 original=base.replace
 before=[base.fingerprint(a) for a,b in paths]
 for i in range(len(paths)):
  def fault(a,b):
   if b==paths[i][1]:raise OSError('simulated')
   original(a,b)
  base.replace=fault
  try:base.transaction(paths,h/('fail'+str(i)),False)
  except OSError as e:assert str(e)=='simulated'
  else:raise AssertionError()
  assert before==[base.fingerprint(a) for a,b in paths]
 base.replace=original;base.transaction(paths,h/'save',False);assert all(base.fingerprint(a)==base.fingerprint(b) for a,b in paths)
 base.transaction(paths,h/'save',True);assert before==[base.fingerprint(a) for a,b in paths]
print(len(paths),'failure points and clean restore passed')
