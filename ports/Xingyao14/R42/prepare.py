from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp,plistlib
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R42';prev=root/'R41';os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(prev/'SHA256SUMS')=='25c12ca156170459140890db427effd4db3ac6359790ed0345a4b53372208dab'
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=prev,check=True,stdout=sp.DEVNULL)
s=(prev/'install41.py').read_text().replace('Xingyao-R41','Xingyao-R42').replace("('R41',None)","('R41','"+sha(prev/'SHA256SUMS')+"'),('R42',None)")
s=s[:s.index('old=')]+'''old='AA06304E-5462-3C66-B087-FA73D7D63174';uid='CB7FCA4C-4370-33EE-A40D-A1DAAB8A3D50'
after=D/'usb/build/PhoenixLab/OpenUSB4.kext';binary='Contents/MacOS/OpenUSB4'
original={'Contents/Info.plist':'744dea898b0ba033ba81a4fc8f9f5b31eeaf349e090a002c04d50b67a59ed2ba',binary:'95cb5a94d41c8387631698863544ea829dcaa27cede955290b43510e871645ea','Contents/_CodeSignature/CodeResources':'6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b'}
need(fp(after)==dict(original,**{binary:'2ff22e0b951208f39cfdff6a8656e6bbe8f54b0971d0975e1a661a01e38d7678'}) and uid in r.read('dwarfdump','--uuid',after/binary),'USB4');r.u.signed(after)
files=[(G/'xywake',D/'xywake')]
base=root/'R33/xywake'
need(sha(base)=='3af65e8e25d6e316c058f0eb596d861661f23d1747e586739068f46f64df9dc4','R33')
def runtime(active):
 sp.run(['/usr/bin/python3','-IB',root/'R41/install41.py','verify'],check=True)
 for dst,src in files:
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else base),dst)
  r.u.signed(src);r.u.signed(dst)
'''+s[s.index('def health():'):]
s=s.replace("root/'R40/install40.py','verify'","D/'firmware.py'").replace('XY74Idle.kext','OpenUSB4.kext').replace('undo-r41','undo-r42').replace('fp(dst)==fp(after if active else before)','fp(dst)==(fp(after) if active else original)').replace("  runtime(active);", "  need(fp(oc/'Kexts/XY74Idle.kext')==fp(root/'R41/idle/build/PhxS0ix.kext'),'R41 idle')\n  runtime(active);")
s=s[:s.index('  for i,p in enumerate(')]+'''  need(fp(saved/'0')==fp(base) and fp(saved/'1')==original,'backup')
'''+s[s.index(' except BaseException:'):];s=s.replace('R41 EFI, ocvalidate, input wake guards','R42 EFI, ocvalidate, USB4 and wake service').replace('R41 scripts','R42 deployed files').replace('R41 preflight','R42 preflight')
(d/'install42.py').write_text(s);shutil.copy(src/'firmware.py',d)
assert sha(d/'firmware.sha256')=='0ddff717aae209cd7b5bc44961033a8f2129249dcb1e8069cc48077f0443f345'
with (d/'SHA256SUMS').open('w') as f:
 for p in [d/'install42.py',d/'xywake',d/'firmware.py',d/'firmware.sha256',*sorted((d/'usb/build/PhoenixLab/OpenUSB4.kext').rglob('*'))]:
  if p.is_file():print(sha(p),p.relative_to(d),sep='  ',file=f)
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(d/'SHA256SUMS')).replace('install41.py','install42.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R42 · 备份 EFI，更新空闲 USB4 睡眠管理和唤醒服务，保留 R40 GPU 和 R41 输入驱动。不会自动重启。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
a=(prev/'audit.py').read_text().replace("here/'idle/build", "here.parent/'R41/idle/build").replace("(here if dst.name=='r18-power.sh'", "(here.parent/'R41' if dst.name=='r18-power.sh'").replace("src=pair/'xywake'","src=here/'xywake'").replace('install41.py','install42.py').replace('R41 active','R42 active').replace("require(read(h/'tmp/topology')==(h/'topology.txt').read_text().strip(),'selector 30')", """require('CB7FCA4C-4370-33EE-A40D-A1DAAB8A3D50' in loaded,'OpenUSB4')
sp.run(['/usr/bin/python3','-IB',here/'firmware.py','live'],check=True)
import plistlib
nodes=plistlib.loads(sp.check_output(['ioreg','-arc','OpenUSB4','-d1']))
require(sorted(n.get('AMDControllerFunction',0) for n in nodes)==[5,6] and all(n.get('AMDState')=='host-router-enumerated' for n in nodes),'dual NHI')""")
(d/'audit.py').write_text(a);(d/'postboot.py').write_text((prev/'postboot.py').read_text().replace('R41/','R42/').replace('r41audit','r42audit'))
(d/'resume.sh').write_text((prev/'resume.sh').read_text().replace('install41.py','install42.py').replace('r40audit','r41audit').replace('R40/','R41/').replace('R41 ready','R42 ready'))
for n in ('resume.sh','Local.command'):sp.run(['bash','-n',d/n],check=True)
for p in d.glob('*.py'):compile(p.read_text(),str(p),'exec')
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R41',b'R42').replace(b'r41once',b'r42once'))
