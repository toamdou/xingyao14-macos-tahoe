from pathlib import Path as P
import sys,json,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R37';sys.path.insert(0,str(root/'R28'));import upgrade as u
u.signed(d/u.app.name);m=d/'app-manifest.json';m.write_text(json.dumps(u.fingerprint(d/u.app.name),sort_keys=True))
shutil.copy(src/'update.py',d/'update.py')
a=(root/'R36/audit.py').read_text().replace(" if (root/'payload'/k.name).is_dir():", " if k.name=='PhxBringup.kext':k=here.parent/'R36/bringup/build/PhxBringup.kext'\n if (root/'payload'/k.name).is_dir():").replace('R36/app-manifest','R37/app-manifest').replace(u.sha(root/'R36/app-manifest.json'),u.sha(m)).replace('R36 active','R37 active')
a+='''\nfor key in ('reads','status','lo','hi'):print('DPM table',key,val('xy36_dpm_'+key))
'''
compile(a,'audit.py','exec');(d/'audit.py').write_text(a)
(d/'SHA256SUMS').write_text(''.join(u.sha(d/n)+'  '+n+'\n' for n in ['update.py','audit.py','app-manifest.json','Local.command']))
