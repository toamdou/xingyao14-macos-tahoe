from pathlib import Path as P
import hashlib,shutil,plistlib,subprocess as sp,os
root=P(__file__).resolve().parents[4];d=root/'R40';old=root/'R39';os.umask(0o077)
seal=hashlib.sha256((d/'SHA256SUMS').read_bytes()).hexdigest()
s=(old/'Local.command').read_text().replace('7b1edbc3a948f9a858a620fdcda0ccc48e3b0ef5e70a6bf7d653ebe86fc9fdc4',seal).replace('repair.py','install40.py')
s=s[:s.index("echo '星耀")]+"echo '星耀 R40 · 备份 EFI，安装 GPU 唤醒修复并同步三处启动和恢复校验，保留安全睡眠档。不会自动重启。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
a=(old/'audit.py').read_text().replace("here.parent/'R36/bringup", "here.parent/'R40/bringup").replace('repair.py','install40.py').replace('R39 active','R40 active')
p=(old/'postboot.py').read_text().replace('R39/','R40/').replace('r39audit','r40audit')
for n,t in [('audit.py',a),('postboot.py',p)]:compile(t,n,'exec');(d/n).write_text(t)
s=(old/'resume.sh').read_text().replace('repair.py','install40.py').replace('R39 ready','R40 ready').replace('python3 -IB postboot.py --prepare', '''python3 -IB postboot.py --prepare
python3 -IB - <<'PY2'
from pathlib import Path as P
import plistlib
p=P.home()/'Library/LaunchAgents/local.xingyao.r39audit.plist'
if p.exists() and plistlib.loads(p.read_bytes())['ProgramArguments'][2]==str(P.cwd().parent/'R39/postboot.py'):p.rename(P('tmp/r39audit.before'))
PY2''')
(d/'resume.sh').write_text(s)
for n in ('Local.command','resume.sh'):sp.run(['bash','-n',d/n],check=True)
shutil.copy(old/'tmp/unlock',d/'tmp/unlock')
v=plistlib.loads((old/'tmp/once.plist').read_bytes().replace(b'R39',b'R40').replace(b'r39once',b'r40once'))
(d/'tmp/once.plist').write_bytes(plistlib.dumps(v))
