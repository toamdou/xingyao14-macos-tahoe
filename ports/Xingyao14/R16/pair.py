import sys,hashlib,subprocess,tarfile,re
from pathlib import Path as P
x=P('Xingyao/ports/Xingyao14');sys.path.insert(0,str(x/'R14'));import panel
d=P('R16/payload');panel.K=d/'XY74Panel.kext';panel.P=d
k=panel.K;acc=d/'PhxAccel.kext/Contents/MacOS/PhxAccel';panel.OLD=panel.NEW;panel.NEW=bytes.fromhex('005c5979f8bf32f0a93cdc176b5aea24')
assert hashlib.sha256(acc.read_bytes()).hexdigest()=='c32b9ebb007f60b60638dfbcea6e9b1b180465662796a4f06d758817a7b792d8'
syms=subprocess.check_output(['nm','-an',acc],text=True);source=(x/'R10.1/Drivers/Panel/XingyaoPanelBridge.cpp').read_text();targets=set(re.findall(r'"(__ZN8PhxAMDFB\w+)"',source));assert len(targets)==14 and all(i in syms for i in targets)
with tarfile.open('私有备份/R15回退链.tar.gz') as t:
 for i in t:
  if i.isfile() and i.name.startswith('Xingyao-R14/payload/XY74Panel.kext/'):
   f=d/P(i.name).relative_to('Xingyao-R14/payload');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(t.extractfile(i).read());f.chmod(i.mode)
f=k/panel.EXE;b=f.read_bytes();assert hashlib.sha256(b).hexdigest()=='94e41a40cca493d190143a4de918f3099ed4afe0eb23939f8d34adec3b5f19f3'
for off in [0,8]:
 old=panel.OLD[off:off+8];assert b.count(old)==2;b=b.replace(old,panel.NEW[off:off+8])
panel.validate(b,acc.read_bytes());f.write_bytes(b);subprocess.run(['codesign','-fs','-',k],check=True);panel.check()
