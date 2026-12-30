from pathlib import Path as P
import hashlib,sys,shutil,os,subprocess as sp
src=P(__file__).resolve().parent;here=P(sys.argv[1]).resolve();old=here.parent/'R28'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['System.command','install.py']:shutil.copy(src/n,here/n)
(here/'System.command').chmod(0o755)
sp.run(['codesign','-fs','-',here/'payload/xy-hdmi-idle'],check=True)
a=(old/'audit.py').read_text().replace('h=P(__file__).resolve().parent;', '''root=P(__file__).resolve().parent
h=root.parent/'R28';''').replace(' f,=(k/', ''' if (root/'payload'/k.name).is_dir():k=root/'payload'/k.name
 f,=(k/''').replace(' if dst==u.app', ''' if (root/'payload'/src.name).exists():src=root/'payload'/src.name
 if dst==u.app''').replace("require('state = running' in read('launchctl','print','system/local.xingyao.r18power')", """sp.run(['/usr/bin/python3','-IB',root/'install.py','runtime'],check=True)
require('state = running' in read('launchctl','print','system/local.phxcppcd'),'CPPC service')
require('state = running' in read('launchctl','print','system/local.xingyao.r18power')""").replace('mode=(u.GPU/', '''sleep=u.GPU/'ctl/sleep-mode'
shallow=sleep.exists() and sleep.read_text().strip()=='shallow'
require(val('phxs0ix_oshint')==str(int(not shallow)),'OS_HINT')
print('PEP',val('xy32_pep_stage'))
mode=(u.GPU/''').replace('strip();require([int(val(k))','strip();mode="safe" if shallow else mode;require([int(val(k))').replace('R28 active','R32 active')
compile(a,'audit.py','exec');(here/'audit.py').write_text(a)
p=old/'postboot.py';orig=here/'postboot.original';
if not orig.exists():shutil.copy(p,orig)
assert sha(orig)=='9a36610e155ab0799ae0115e29fb1b419dcb0c9b1d4bb0b6ec8640d1159f49d7'
s=orig.read_text().replace(" for script in ['audit.py','wake-trace.py']:",""" audit='../R32/audit.py' if P('/Users/Shared/gpu/xy-wifi-wake').is_file() else 'audit.py'
 for script in [audit,'wake-trace.py']:""")
assert sha(p)==sha(orig) or p.read_text()==s
compile(s,'postboot.py','exec');p.write_text(s)
files=[here/n for n in ('System.command','install.py','audit.py')]+[f for f in sorted((here/'payload').rglob('*')) if f.is_file()]
(here/'SHA256SUMS').write_text(''.join(sha(f)+'  '+str(f.relative_to(here))+'\n' for f in files))
