"""One request, one foreground Terminal. No cached administrator sessions."""
from pathlib import Path as P
import os,sys,subprocess as sp,tempfile,time,shlex

def script(action,helper):
 if action not in ('install','undo'):raise ValueError('unknown action')
 return '''#!/bin/bash
set -u
umask 077
cd "$(/usr/bin/dirname "$0")" || exit 2
finish(){ printf '%s' "$1" > .rc && /bin/mv .rc result; }
trap 'finish 130; exit 130' HUP INT TERM
[[ -f pending ]] || exit 2
/bin/bash '''+shlex.quote(str(helper))+' 37 '+action+'''
rc=$?
finish "$rc"
exit "$rc"
'''

def main(action):
 here=P(__file__).resolve().parent;os.umask(0o077)
 with tempfile.TemporaryDirectory(dir=here/'tmp') as tmp:
  p=P(tmp);cmd=p/'星耀本机授权.command';cmd.write_text(script(action,here/'LocalAuth.command'));cmd.chmod(0o700)
  (p/'pending').touch();sp.run(['/usr/bin/open','-b','com.apple.Terminal',cmd],check=True)
  deadline=time.monotonic()+300
  while time.monotonic()<deadline:
   if (p/'result').exists():
    rc=int((p/'result').read_text());return rc if 0<=rc<=255 else 1
   time.sleep(.3)
  print('未收到结果，请检查本机终端。操作可能仍在进行，切勿重复提交。');return 1
if __name__=='__main__':sys.exit(main(*sys.argv[1:]))
