from pathlib import Path as P
import subprocess as sp,hashlib,shutil,os
s=P(__file__).resolve().parent;root=s.parents[3];d=root/'R47';old=root/'R43';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (d/'local.log').exists()
bin='idle/build/PhxS0ix.kext/Contents/MacOS/PhxS0ix';uid=sp.check_output(['dwarfdump','--uuid',d/bin],text=True).split()[1]
a=(old/'install43.py').read_text().replace('Xingyao-R43','Xingyao-R47').replace("('R43',None)","('R43','"+sha(old/'SHA256SUMS')+"'),('R47',None)").replace('8AABDC19-D758-30E8-B48F-8CB1F1BEB1DB',uid).replace('0A41F0E1-1028-3F7A-8EEB-B9B83A1CE78C','8AABDC19-D758-30E8-B48F-8CB1F1BEB1DB').replace("root/'R41/idle", "root/'R43/idle").replace('a008aa3fa05831bc78741fc2fcbdba6173ae3e33cf6b409a9a7662c84c8990d0',sha(d/bin)).replace('3a9d7fb0895f6ffa9713d7f1b9e765ce1edaf82c154e2bb475c70619e35b1f77',sha(old/bin))
i=a.index('files=');j=a.index(' need(r.sha',i)
a=a[:i]+'''app=P('/Applications/XingyaoControlCenter.app')
files=[(G/n,D/n) for n in ['r18-power.sh','phxcppcd.sh','xywake']]+[(app,D/app.name)]
prior=[root/'R43/r18-power.sh',root/'R35/phxcppcd.sh',root/'R44/xywake',root/'R46'/app.name]
def runtime(active):
 for n in ('bringup5.sh','vcnup/recover_vcn.sh'):need(fp(G/n)==fp(root/'R40'/P(n).name),n)
 for i,(dst,src) in enumerate(files):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else prior[i]),dst)
  if i==0:need(uid in src.read_text() and old not in src.read_text(),'idle UUID')
  if i<2:sp.run(['bash','-n',src],check=True)
  else:
   for path in (src,dst):sp.run(['codesign','--verify','--strict',path],check=True)
'''+a[j:]
a=a.replace(" need(fp(G/'xywake')==fp(root/'R42/xywake'),'wake')",'').replace("b'safe\\n','baseline mode'","b'board\\n','baseline mode'").replace("need(r.read('sysctl','-n','debug.phx_wake_fence_ok','debug.nvaccel_iop_fail').split()==['3','0'],'GPU recovery')", "need(r.read('sysctl','-n','debug.phx_wake_fence_ok')==r.read('sysctl','-n','debug.phx_deep_idle_wakes'),'GPU recovery')").replace(",(G/'ctl/r20-sleep',D/'r20-sleep')",'').replace("(b'board\\n' if active else b'safe\\n')","b'board\\n'").replace('undo-r43','undo-r47').replace('R43 EFI','R47 EFI')
i=a.index("  need(fp(saved/'0')");j=a.index(' except BaseException',i);a=a[:i]+'''  for i,p in enumerate(prior+[before]):need(fp(saved/str(i))==fp(p),'backup')
'''+a[j:];(d/'install47.py').write_text(a)
(d/"install47.py").write_text(a.replace("R43 scripts verified","R47 scripts verified").replace("R43 preflight passed","R47 preflight passed"))
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install47.py','r18-power.sh','phxcppcd.sh','xywake','idle/build/PhxS0ix.kext','XingyaoControlCenter.app'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
prev=root/'R46';a=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(seal)).replace('install46.py','install47.py');a=a[:a.index("echo '星耀")]+"echo '星耀 R47 · 备份并更新 EFI 睡眠驱动、功耗和唤醒服务、控制中心。保留启动接管、SSE 和密码设置。不重启。请在本机验证管理员身份。'\n"+a[a.index('seal='):];(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((prev/'resume.sh').read_text().replace('install46.py','install47.py'))
for n in ('Local.command','resume.sh'):sp.run(['bash','-n',d/n],check=True)
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R46',b'R47').replace(b'r46once',b'r47once'))
