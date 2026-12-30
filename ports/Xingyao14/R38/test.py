from pathlib import Path as P
import os,sys,subprocess as sp,tempfile
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R38';sys.path.insert(0,str(src));from terminal import script
for bad in ('','-k','install;exit','verify','undo\n'):
 try:script(bad,P('/dev/null'))
 except ValueError:continue
 raise AssertionError(bad)
with tempfile.TemporaryDirectory(dir=d/'tmp') as tmp:
 p=P(tmp);helper=p/"Fake 'local' request";cmd=p/'Test.command'
 for action in ['install','undo']:
  cmd.write_text(script(action,helper))
  for code in (0,1,130):
   helper.write_text(f'[[ "$1:$2" == "37:{action}" ]] || exit 99\necho run >> calls\nexit {code}\n')
   (p/'pending').touch();assert sp.run(['bash',cmd]).returncode==code
   assert (p/'result').read_text()==str(code);(p/'pending').unlink();(p/'result').unlink()
   assert sp.run(['bash',cmd]).returncode==2
 assert len((p/'calls').read_text().splitlines())==6
for v in (30,33,34,35,36,37):
 for a in ['install','undo']:
  assert sp.run(['/bin/bash',d/'LocalAuth.command',str(v),a],stdin=sp.DEVNULL,stdout=sp.DEVNULL).returncode==2
print('12 local-only preflights, 6 simulated results, stale request and input rejection passed')
