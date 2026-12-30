set -eu
cd "$(dirname "$0")"
mkfifo -m 600 .result
trap 'rm -f .result' EXIT
open -a Terminal "$PWD/Local.command"
python3 -IB - <<'PY'
import os,select,sys
f=os.open('.result',os.O_RDONLY|os.O_NONBLOCK)
if not select.select([f],[],[],150)[0]:sys.exit('Local authorization pending')
rc=os.read(f,32);print('local result',rc);sys.exit(int(rc))
PY
python3 -IB update.py verify
launchctl kickstart -k gui/$(id -u)/local.xingyao.controlcenter
python3 -IB - <<'PY'
import subprocess as sp,time
from pathlib import Path as P
time.sleep(4);exe='/Applications/XingyaoControlCenter.app/Contents/MacOS/XingyaoControlCenter'
pid,=sp.check_output(['pgrep','-f','^'+exe+'$'],text=True).split();print('control center',pid)
assert 'i'+str(P(exe).stat().st_ino) in sp.check_output(['lsof','-a','-p',pid,'-d','txt','-Fi'],text=True).splitlines()
PY
