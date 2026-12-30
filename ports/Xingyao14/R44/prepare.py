from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R44';prev=root/'R43';os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(prev/'SHA256SUMS')=='5a454cde99bb889b0255693fc50c670e4476df94f32df22a97d6fd1654f9c6c4'
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=prev,check=True,stdout=sp.DEVNULL)
s=(prev/'install43.py').read_text().replace('Xingyao-R43','Xingyao-R44').replace("('R43',None)",repr(('R43',sha(prev/'SHA256SUMS')))+",('R44',None)")
s=s[:s.index('old=')]+'''old='B64B0246-B7C0-31F1-B99F-8AE4290358BA';uid='DDD7363C-C8DC-3058-9965-6E3E14FB7FC1'
before=root/'R28/payload/XingyaoPowerButton.kext';after=D/'payload/XingyaoPowerButton.kext';binary='Contents/MacOS/XingyaoPowerButton'
need(sha(before/binary)=='5d7a7508c8c6a0317fca96bae9de80431dfaf6dc212a5bd2b54ed8cb740f4521','before')
need(sha(after/binary)=='0df6e6dbc2110bd5b9a76d6259385a373ce4beb368e17aba9d4edd3db52c03dc' and uid in r.read('dwarfdump','--uuid',after/binary),'candidate');r.u.signed(after)
app=r.u.app;files=[(G/'xywake',D/'xywake'),(app,D/app.name)];prior=[root/'R42/xywake',root/'R37'/app.name,before]
need(sha(D/'xywake')=='8b530e46f870a44783c75f2bbf33c270b76c7b0a701b3ef2382d226a795c4e96','service')
need(sha(D/app.name/'Contents/MacOS/XingyaoControlCenter')=='49de5e2e3001cbb3c7702291683d48b05f4134011e78582d0cca59931b06bcf1','app')
need(sha(prior[0])=='a7934e8aa4fdb719d0b5665fa147a8b5ccb39a4c274243f80c3ba4c51723ae56','prior wake')
import json
manifest=root/'R37/app-manifest.json'
need(sha(manifest)=='4faa46ee9ec4b3e243e855de6438c76981db5cc17e52529f229543e7ae3e82ad' and fp(prior[1])==json.loads(manifest.read_text()),'prior app')
def runtime(active):
 for i,(dst,src) in enumerate(files):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else prior[i]),dst)
  r.u.signed(src);r.u.signed(dst)
 need(fp(G/'r18-power.sh')==fp(root/'R43/r18-power.sh'),'R43')
'''+s[s.index(' need(r.sha(r.u.r.KC)'):]
s=s.replace(" need(fp(G/'xywake')==fp(root/'R42/xywake'),'wake')",'').replace(" need((G/'ctl/r20-sleep').read_bytes()==b'safe\\n','baseline mode')",'').replace("'debug.phx_wake_fence_ok','debug.nvaccel_iop_fail').split()==['3','0']","'debug.nvaccel_iop_fail').strip()=='0'").replace('>=60','>=40').replace('XY74Idle.kext','XingyaoPowerButton.kext').replace("paths=files+[(dst,after),(G/'ctl/r20-sleep',D/'r20-sleep')]",'paths=files+[(dst,after)]').replace('undo-r43','undo-r44')
s=s[:s.index("  need((G/'ctl/r20-sleep')")]+'''  need(fp(oc/'Kexts/XY74Idle.kext')==fp(root/'R43/idle/build/PhxS0ix.kext'),'R43 idle')
'''+s[s.index('  runtime(active);'):]
s=s[:s.index("  need(fp(saved/'0')")]+'''  for i,p in enumerate(prior):need(fp(saved/str(i))==fp(p),'backup')
'''+s[s.index(' except BaseException:'):];s=s.replace('R43 EFI, ocvalidate, PEP, board mode','R44 EFI, ocvalidate, power actions, app').replace('R43 scripts','R44 runtime').replace('R43 preflight','R44 preflight')
(d/'install44.py').write_text(s)
with (d/'SHA256SUMS').open('w') as f:
 for p in [d/'install44.py',d/'xywake',*sorted((d/'payload/XingyaoPowerButton.kext').rglob('*')),*sorted((d/'XingyaoControlCenter.app').rglob('*'))]:
  if p.is_file():print(sha(p),p.relative_to(d),sep='  ',file=f)
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(d/'SHA256SUMS')).replace('install43.py','install44.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R44 · 备份 EFI，安装短按电源键与开合盖策略、唤醒服务和控制中心。保留 R43，不重启。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
a=(prev/'audit.py').read_text().replace("here/'idle/build", "here.parent/'R43/idle/build").replace("(here if dst.name", "(here.parent/'R43' if dst.name").replace("src=here.parent/'R42/xywake'","src=here/'xywake'").replace('install43.py','install44.py').replace('R43 active','R44 active').replace(' f,=(k/'," if k.name=='XingyaoPowerButton.kext':k=here/'payload'/k.name\n f,=(k/")
a=a[:a.index(' if dst==u.app')]+''' if dst==u.app:src=here/u.app.name
 if dst.is_absolute():require(fingerprint(dst)==fingerprint(src),dst)
'''+a[a.index("require('state = running'"):]
a=a.replace("sp.run(['/usr/bin/python3','-IB',here.parent/'R37/update.py','verify'],check=True)",'''status=read(u.GPU/'xywake','--status');print(status)
m=re.fullmatch(r'saved=(\\d+) active=(\\d+) lid=(-?\\d+)',status);require(m and m[1]==m[2],'power actions')''')
(d/'audit.py').write_text(a);(d/'postboot.py').write_text((prev/'postboot.py').read_text().replace('R43/','R44/').replace('r43audit','r44audit'))
s=(prev/'resume.sh').read_text().replace('install43.py','install44.py').replace('r42audit','r43audit').replace('R42/','R43/').replace('R43 ready','R44 ready');restart=(root/'R37/activate.sh').read_text();(d/'resume.sh').write_text(s+restart[restart.index('launchctl kickstart'):])
for n in ('resume.sh','Local.command'):sp.run(['bash','-n',d/n],check=True)
for p in d.glob('*.py'):compile(p.read_text(),str(p),'exec')
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R43',b'R44').replace(b'r43once',b'r44once'))
