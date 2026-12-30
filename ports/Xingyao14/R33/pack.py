from pathlib import Path as P
import hashlib,shutil
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R33';base=root/'R32'
shutil.copy(src/'pair.py',out/'pair.py')
s=(base/'audit.py').read_text().replace('root=P(__file__).resolve().parent',"pair=P(__file__).resolve().parent;root=pair.parent/'R32'").replace(' if dst==u.app'," if dst.name=='xywake':src=pair/'xywake'\n if dst==u.app").replace("root/'install.py','runtime'","pair/'pair.py','verify'").replace('R32 active','R33 active')
compile(s,'audit.py','exec');(out/'audit.py').write_text(s)
cmd=(src.parent/'R32/Local.command').read_text().replace('星耀 R32 · 备份并更新 EFI 内屏和睡眠驱动、无线恢复及调度服务。','星耀 R33 · 备份并更新睡醒服务和无线定向重连，不修改 EFI。').replace('exec /usr/bin/python3 -IB install.py install','exec /usr/bin/python3 -IB pair.py "$2"').replace('bash "$seal" 2>&1','bash "$seal" "${1:-install}" 2>&1')
(out/'Local.command').write_text(cmd);(out/'Local.command').chmod(0o700)
(out/'SHA256SUMS').write_text(''.join(hashlib.sha256((out/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in ['Local.command','pair.py','audit.py','xywake','xy-wifi-wake']))
