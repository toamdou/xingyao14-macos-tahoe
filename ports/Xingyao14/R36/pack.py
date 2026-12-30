from pathlib import Path as P
import sys,json,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R36';old=root/'R35';sys.path.insert(0,str(root/'R28'));import upgrade as u
seal='8449bb045ac3e545b39c035ccd1d18cc4efc79b26198a0b4eec97b8868b4526a';assert u.sha(old/'SHA256SUMS')==seal
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=old,stdout=sp.DEVNULL,check=True)
u.signed(d/u.app.name);manifest=d/'app-manifest.json';manifest.write_text(json.dumps(u.fingerprint(d/u.app.name),sort_keys=True))
s=(old/'update.py').read_text().replace("('R35',None)",f"('R35','{seal}'),('R36',None)").replace('Xingyao-R35','Xingyao-R36').replace('R34/app-manifest','R35/app-manifest').replace(u.sha(root/'R34/app-manifest.json'),u.sha(old/'app-manifest.json')).replace("'R29')","'R35')")
s=s.replace("paths=[(r.GPU/n,d/n) for n in ['r20-policy.py','phxcppcd.sh']]", "paths=[(r.GPU/'zcperm.sh',d/'zcperm.sh')]").replace("src=(d if active else root/'R34')/dst.name", "src=root/'R35'/dst.name")
s=s.replace(" need(r.fp(paths[0][0])==r.fp((d if active else root/'R34')/'r20-policy.py'),'policy')", """ need(r.fp(r.GPU/'r20-policy.py')==r.fp(root/'R35/r20-policy.py'),'policy')
 need(r.fp(paths[0][0])==(r.fp(d/'zcperm.sh') if active else 'c144fa87adf29a5dfd85011b0de177d563062f573c899074b5b53585c8e14d9f'),'guard')
 r.validate(paths[0][0]);r.validate(d/'zcperm.sh')""")
s=s.replace('   r.transaction(paths,backup,undo)', '''   for n in ['zcperm-disable','zerocopy-off']:
    flag=r.GPU/n;need(flag.is_file() and not flag.is_symlink() and flag.stat().st_uid==0,n)
   need(r.read('sysctl','-n','debug.phxfb_zerocopy')=='0' and not P('/var/run/xy101.trial').exists(),'active lease')
   need('state = not running' in r.read('launchctl','print','system/local.xingyao.zcperm'),'guard active')
   r.transaction(paths,backup,undo)''').replace("'R35 verified'","'R36 verified'").replace("print('R35',action", "print('R36',action")
compile(s,'update.py','exec');(d/'update.py').write_text(s)
a=(old/'audit.py').read_text().replace('R35/app-manifest','R36/app-manifest').replace(u.sha(old/'app-manifest.json'),u.sha(manifest)).replace('R35 active','R36 active').replace('src=here/dst.name',"src=here.parent/'R35'/dst.name")
a+='''\nfor k in ('dpm_min','dpm_max','hardmin','softmax','race_boosts','race_drops','race_burst_busy','gfxoff_fast','errors'):print(k,val('phx_pm_'+k))
'''
compile(a,'audit.py','exec');(d/'audit.py').write_text(a)
local=(root/'R33/Local.command').read_text().replace('R33 · 备份并更新睡醒服务和无线定向重连','R36 · 备份更新控制中心和零拷贝保护程序，保留 SSE').replace('pair.py','update.py');(d/'Local.command').write_text(local);(d/'Local.command').chmod(0o700)
(d/'SHA256SUMS').write_text(''.join(u.sha(d/n)+'  '+n+'\n' for n in ['update.py','audit.py','app-manifest.json','zcperm.sh','Local.command']))
