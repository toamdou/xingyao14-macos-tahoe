from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp
s=P(__file__).resolve().parent;root=s.parents[3];d=root/'R48';prev=root/'R47';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (d/'install.log').exists()
a=(prev/'install47.py').read_text().replace('Xingyao-R47','Xingyao-R48').replace("('R47',None)","('R47','"+sha(prev/'SHA256SUMS')+"'),('R48',None)")
i=a.index('before=root');j=a.index(' need(r.sha',i)
a=a[:i]+'''before=root/'R40/bringup/build/PhxBringup.kext';after=D/'bringup/build/PhxBringup.kext'
panel=D/'payload/XY74Panel.kext';priorPanel=root/'R32/payload/XY74Panel.kext'
def uuid(k):
 exe,=(k/'Contents/MacOS').iterdir();r.u.signed(k);return r.read('dwarfdump','--uuid',exe).split()[1]
newGPU=uuid(after);newPanel=uuid(panel)
files=[(G/n,D/P(n).name) for n in ['r18-power.sh','bringup5.sh','vcnup/recover_vcn.sh','xywake']]
prior=[root/'R47/r18-power.sh',root/'R40/bringup5.sh',root/'R40/recover_vcn.sh',root/'R47/xywake']
def runtime(active):
 for i,(dst,src) in enumerate(files):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else prior[i]),dst)
  if i==0:need(uid in src.read_text() and newPanel in src.read_text(),'panel and idle UUID')
  if i<3:
   need(src.read_text().count(newGPU)==1 and uuid(before) not in src.read_text(),'bringup UUID');sp.run(['bash','-n',src],check=True)
  else:
   for path in (src,dst):sp.run(['codesign','--verify','--strict',path],check=True)
'''+a[j:]
a=a.replace("need(old in r.read('kmutil','showloaded').upper(),'baseline')", "loaded=r.read('kmutil','showloaded').upper();need((old in loaded or uid in loaded) and uuid(before) in loaded and uuid(priorPanel) in loaded,'baseline')").replace("dst=oc/'Kexts/XY74Idle.kext';paths=files+[(dst,after)]", "dst=oc/'Kexts/XY74Bringup.kext';pd=oc/'Kexts/XY74Panel.kext';paths=files+[(dst,after),(pd,panel)]").replace('undo-r47','undo-r48').replace("need(fp(oc/'Kexts/XY74Bringup.kext')==fp(root/'R40/bringup/build/PhxBringup.kext'),'R40 GPU')", "need(fp(oc/'Kexts/XY74Idle.kext')==fp(root/'R47/idle/build/PhxS0ix.kext'),'R47 idle')\n  need(fp(pd)==fp(panel if active else priorPanel),'SDC4203');r.u.signed(pd)").replace("[p for p in dst.rglob('*') if p.is_file()]", "[p for k in (dst,pd) for p in k.rglob('*') if p.is_file()]").replace('prior+[before]','prior+[before,priorPanel]').replace('R47 EFI, ocvalidate, PEP','R48 EFI, ocvalidate, panel').replace('R47 scripts','R48 scripts').replace('R47 preflight','R48 preflight')
for n in ['hdmi/dcn_3_1_4_dmcub.bin','hdmi/vbios.bin','phxctl/phxctl']:
 a=a.replace('def health():',f" need(sha(G/'{n}')=='{sha(P('/Users/Shared/gpu')/n)}','display dependency')\ndef health():")
(d/'install48.py').write_text(a)
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install48.py','r18-power.sh','bringup5.sh','recover_vcn.sh','xywake','bringup/build/PhxBringup.kext','payload/XY74Panel.kext'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
a=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(seal)).replace('install47.py','install48.py').replace('local.log','install.log');a=a[:a.index("echo '星耀")]+"echo '星耀 R48 · 备份并更新 EFI 三星内屏、显示恢复及配套唤醒服务。保留启动接管、SSE。不重启。请在本机验证管理员身份。'\n"+a[a.index('seal='):];(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((prev/'resume.sh').read_text().split('launchctl kickstart')[0].replace('install47.py','install48.py'))
for n in ('Local.command','resume.sh'):sp.run(['bash','-n',d/n],check=True)
(d/'tmp/install.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R47',b'R48').replace(b'r47once',b'r48install').replace(b'unlock.log',b'deploy.log').replace(b'unlock.err',b'deploy.err'))
