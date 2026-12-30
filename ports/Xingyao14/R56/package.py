from pathlib import Path as P
import hashlib,shutil,re
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R56';b=r/'R54';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(d/'install56.py').write_text((b/'install54.py').read_text().split('def runtime(')[0]+(s/'install.inc').read_text())
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install56.py','r18-power.sh','bringup5.sh','recover_vcn.sh','xywake','bringup/build/PhxBringup.kext','idle/build/PhxS0ix.kext'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
a=(b/'Local.command').read_text().replace(sha(b/'SHA256SUMS'),sha(seal)).replace('install54.py','install56.py');a=re.sub("echo '星耀.*", "echo '星耀 R56 · 备份 EFI，安装浅睡唤醒、SMU 等待修正及匹配服务。不会重启或睡眠。'",a);(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((b/'resume.sh').read_text().replace('install54.py','install56.py'))
shutil.copy2(b/'tmp/unlock',d/'tmp/unlock');(d/'tmp/install.plist').write_text((b/'tmp/install.plist').read_text().replace('R54','R56').replace('r54install','r56install'))
