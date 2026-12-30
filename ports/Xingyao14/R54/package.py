from pathlib import Path as P
import hashlib,shutil,re
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R54';b=r/'R51';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (d/'install.log').exists()
if not (d/'tmp/prior.app').exists():shutil.copytree('/Applications/XingyaoControlCenter.app',d/'tmp/prior.app',symlinks=True)
a=(b/'install51.py').read_text().split('def apply(')[0].replace('D=P(__file__).resolve().parent;',"D=P(__file__).resolve().parent.parent/'R51';").replace("('R51',None)","('R51','5379e310847f02f3090d17db5b481edf600f595fc1584e9a9d9314340d6831b5')")+(s/'install.inc').read_text();(d/'install54.py').write_text(a)
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install54.py','r18-power.sh','phxcppcd.sh','r20-policy.py','tmp/prior.py','tmp/prior.app','XingyaoControlCenter.app','idle/build/PhxS0ix.kext'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
a=(b/'Local.command').read_text().replace(sha(b/'SHA256SUMS'),sha(seal)).replace('install51.py','install54.py');a=re.sub("echo '星耀.*", "echo '星耀 R54 · 备份并更新控制中心、调度和 EFI EC 遥测及三档键盘灯接口。不会重启、睡眠或刷写固件。'",a);(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((b/'resume.sh').read_text().replace('install51.py','install54.py'))
shutil.copy2(b/'tmp/unlock',d/'tmp/unlock');(d/'tmp/install.plist').write_text((b/'tmp/install.plist').read_text().replace('R51','R54').replace('r51install','r54install'))
