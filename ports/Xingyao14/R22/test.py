from pathlib import Path as P
import json,subprocess as sp,os
os.chdir(P(__file__).resolve().parent.parent)
for name in json.loads(P('R22/before/after.json').read_text()):
 if not name.endswith('.command'):continue
 s=P(name).read_text();s=s[s.index('if [[ -t 0'):].split('\nfi\n')[0]+'\nfi\n';s=s.replace('-t 0','1 == 1').replace('$(/usr/bin/stat -f %u /dev/console)','$(/usr/bin/id -u)').replace('/usr/bin/sudo -k --','mock').replace('osascript - ', 'mockgui - ').replace('tee "$action.log"','cat')
 for env,target in [({},'LOCAL'),({'SSH_CONNECTION':'remote'},'GUI'),({'XY_AUTH':'gui'},'GUI')]:
  r=sp.check_output(['/bin/bash','-c','set -eu; action=undo; mock(){ echo LOCAL "$@"; };mockgui(){ echo GUI; };\n'+s],text=True,env={'PATH':'/usr/bin:/bin',**env});assert target in r,(name,r)
 print('PASS',name)
