from pathlib import Path as P
import hashlib,shutil,sys,json
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R34';sys.path.insert(0,str(root/'R28'));import upgrade as u
assert u.fingerprint(u.app)==json.loads((root/'R29/app-manifest.json').read_text())
u.signed(d/u.app.name);manifest=d/'app-manifest.json';manifest.write_text(json.dumps(u.fingerprint(d/u.app.name),sort_keys=True))
shutil.copy(src/'update.py',d/'update.py')
a=(root/'R33/audit.py').read_text().replace('pair=P(__file__).resolve().parent',"here=P(__file__).resolve().parent;pair=here.parent/'R33'").replace(" if dst.name=='xywake'", " if dst.name in ('phxcppcd.sh','r20-policy.py'):src=here/dst.name\n if dst.name=='xywake'").replace('R29/app-manifest.json','R34/app-manifest.json').replace('758c1bab04979090273483409a107f64c2e2b71f6be862dc6e30b5de6c4ffdf7',u.sha(manifest)).replace("pair/'pair.py'","here/'update.py'").replace('R33 active','R34 active')
compile(a,'audit.py','exec');(d/'audit.py').write_text(a)
local=(root/'R33/Local.command').read_text().replace('R33 · 备份并更新睡醒服务和无线定向重连','R34 · 备份并更新控制中心和调度策略').replace('pair.py','update.py');(d/'Local.command').write_text(local);(d/'Local.command').chmod(0o700)
(d/'SHA256SUMS').write_text(''.join(u.sha(d/n)+'  '+n+'\n' for n in ['update.py','audit.py','app-manifest.json','phxcppcd.sh','r20-policy.py','Local.command']))
