from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R43';prev=root/'R42';base=root/'R41';os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder,h in [(prev,'22fd607c146120c7ef7b428c55690d03100d9abee62c28a4b2c9316a724bef60'),(base,'25c12ca156170459140890db427effd4db3ac6359790ed0345a4b53372208dab')]:
 assert sha(folder/'SHA256SUMS')==h
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=folder,check=True,stdout=sp.DEVNULL)
old='0A41F0E1-1028-3F7A-8EEB-B9B83A1CE78C';uid='8AABDC19-D758-30E8-B48F-8CB1F1BEB1DB'
new='a008aa3fa05831bc78741fc2fcbdba6173ae3e33cf6b409a9a7662c84c8990d0'
p=d/'r18-power.sh';p.write_text((base/p.name).read_text().replace(old,uid));p.chmod(0o755)
p=d/'r20-sleep';p.write_text('board\n');p.chmod(0o644)
s=(base/'install41.py').read_text().replace('Xingyao-R41','Xingyao-R43').replace("('R41',None)",repr(('R41',sha(base/'SHA256SUMS')))+','+repr(('R42',sha(prev/'SHA256SUMS')))+",('R43',None)")
s=s.replace(old,uid).replace('6112220E-557B-3727-AB8F-9A140B8F3BCE',old).replace('R32/payload/PhxS0ix','R41/idle/build/PhxS0ix').replace('3a9d7fb0895f6ffa9713d7f1b9e765ce1edaf82c154e2bb475c70619e35b1f77',new).replace('951255deb9a67948d8ec1cc9f33498ad8cc878ad71b1d0c4589ab24ff2d15d12','3a9d7fb0895f6ffa9713d7f1b9e765ce1edaf82c154e2bb475c70619e35b1f77')
s=s.replace("base=root/'R40'/src.name","base=root/'R41'/src.name").replace(" need((G/'ctl/r20-sleep').read_bytes()==b'safe\\n','sleep')",''' mode=G/'ctl/r20-sleep'
 need(not mode.is_symlink() and mode.stat().st_uid==0 and mode.read_text().strip() in ('safe','board','media'),'sleep')
 need(fp(G/'xywake')==fp(root/'R42/xywake'),'wake')''').replace("root/'R40/install40.py','verify'","root/'R42/firmware.py','live'")
s=s.replace('paths=files+[(dst,after)]',"paths=files+[(dst,after),(G/'ctl/r20-sleep',D/'r20-sleep')]").replace('undo-r41','undo-r43').replace('  runtime(active);', '''  need(fp(oc/'Kexts/OpenUSB4.kext')==fp(root/'R42/usb/build/PhoenixLab/OpenUSB4.kext'),'NHI')
  need((G/'ctl/r20-sleep').read_bytes()==(b'board\\n' if active else b'safe\\n'),'mode')
  runtime(active);''')
s=s[:s.index('  for i,p in enumerate(')]+'''  need(fp(saved/'0')==fp(root/'R41/r18-power.sh') and fp(saved/'1')==fp(before) and (saved/'2').read_bytes()==b'safe\\n','backup')
'''+s[s.index(' except BaseException:'):]
s=s.replace('R41 EFI, ocvalidate, input wake guards, safe sleep','R43 EFI, ocvalidate, PEP, board mode').replace('R41 scripts','R43 scripts').replace('R41 preflight','R43 preflight').replace('def health():', '''def health():
 need((G/'ctl/r20-sleep').read_bytes()==b'safe\\n','baseline mode')
 need(r.read('sysctl','-n','debug.phx_wake_fence_ok','debug.nvaccel_iop_fail').split()==['3','0'],'GPU recovery')''')
(d/'install43.py').write_text(s)
with (d/'SHA256SUMS').open('w') as f:
 for p in [d/'install43.py',d/'r18-power.sh',d/'r20-sleep',*sorted((d/'idle/build/PhxS0ix.kext').rglob('*'))]:
  if p.is_file():print(sha(p),p.relative_to(d),sep='  ',file=f)
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(d/'SHA256SUMS')).replace('install42.py','install43.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R43 · 备份 EFI，修正固件待机调用及触控板唤醒，恢复本机 board 电源档。不会自动重启。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
a=(prev/'audit.py').read_text().replace("here.parent/'R41/idle/build", "here/'idle/build").replace("(here.parent/'R41' if", "(here if").replace("src=here/'xywake'","src=here.parent/'R42/xywake'").replace("here/'firmware.py'","here.parent/'R42/firmware.py'").replace('install42.py','install43.py').replace('R42 active','R43 active').replace("require('ready=16 '","import time\nfor _ in range(15):\n if 'ready=16 ' in val('phxs0ix_clpc_stat'):break\n time.sleep(2)\nrequire('ready=16 '")
(d/'audit.py').write_text(a);(d/'postboot.py').write_text((prev/'postboot.py').read_text().replace('R42/','R43/').replace('r42audit','r43audit'))
(d/'resume.sh').write_text((prev/'resume.sh').read_text().replace('install42.py','install43.py').replace('r41audit','r42audit').replace('R41/','R42/').replace('R42 ready','R43 ready'))
for n in ('resume.sh','Local.command','r18-power.sh'):sp.run(['bash','-n',d/n],check=True)
for p in d.glob('*.py'):compile(p.read_text(),str(p),'exec')
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R42',b'R43').replace(b'r42once',b'r43once'))
