from pathlib import Path as P
import hashlib,shutil,subprocess as sp,re
s=P(__file__).resolve().parent;root=s.parents[3];d=root/'R51';prev=root/'R48';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (d/'install.log').exists()
for n,p in [('old-media','xy-media.sh'),('old-wake','vcnup/vcnwake.sh')]:shutil.copy2(P('/Users/Shared/gpu')/p,d/'tmp'/n)
a=(prev/'install48.py').read_text().replace('Xingyao-R48','Xingyao-R51').replace("('R48',None)","('R48','"+sha(prev/'SHA256SUMS')+"'),('R51',None)")
a=a[:a.index('before=root')]+(s/'install.inc').read_text()+a[a.index(' need(r.sha'):a.index('def apply(')]+(s/'apply.inc').read_text()+a[a.index('action,=sys'):]
a=a.replace('(old in loaded or uid in loaded) and uuid(before) in loaded and uuid(priorPanel) in loaded','all(uuid(x) in loaded for x in (oldIdle,oldUsb,bring,panel))').replace("'R42/firmware.py','live'","'R42/firmware.py'").replace('def health():','''def health():
 need(sha(G/'vcnup/wake.log')=='c3fa41dd404ed1615466af9f6a6a3d8e6cfafd3052b2f8c49f2f6041cf79449c' and off.is_file() and not off.is_symlink() and not off.stat().st_size,'expected R48 VCN fault guard')
 need(r.read('sysctl','-n','debug.phxvcn','debug.phxmmvm').split()==['0','0'],'VCN quarantined')
 need((G/'fwaddr.log').stat().st_mtime>=int(re.search(r'sec = (\\d+)',r.read('sysctl','-n','kern.boottime'))[1]),'current GPU receipts')
 print('VCN disabled after known ring timeout. Prior VCN receipt is historical only.')''').replace('undo-r48','undo-r51').replace('R48 scripts','R51 scripts').replace('R48 preflight','R51 preflight')
compile(a,'install51.py','exec');(d/'install51.py').write_text(a)
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install51.py','SSDT-XY51.aml','r18-power.sh','xywake','xy-media.sh','vcnwake.sh','tmp/old-media','tmp/old-wake','idle/build/PhxS0ix.kext','usb/build/PhoenixLab/OpenUSB4.kext'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
a=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(seal)).replace('install48.py','install51.py');a=re.sub("echo '星耀.*", "echo '星耀 R51 · 备份并更新 EFI 待机、USB4、EC、三星恢复服务，下一次正常启动恢复媒体初始化。不会自动重启或睡眠。'",a);(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((prev/'resume.sh').read_text().replace('install48.py','install51.py'))
shutil.copy2(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/install.plist').write_text((prev/'tmp/install.plist').read_text().replace('R48','R51').replace('r48install','r51install'))
