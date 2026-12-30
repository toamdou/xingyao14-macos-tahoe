from pathlib import Path as P
import subprocess as sp,hashlib,sys,shutil,json
src=P(__file__).resolve().parent;root=src.parents[3];old=root/'R34';d=root/'R35';sys.path.insert(0,str(root/'R28'));import upgrade as u
assert u.sha(old/'SHA256SUMS')=='06b2f88c68c0e21b91dda05625f4c7e5d277ed2567354951dad6c0fa42271c4f'
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=old,check=True,stdout=sp.DEVNULL)
s=(old/'phxcppcd.sh').read_text().replace('$epp == 224 || $tc', '$epp -ge 224 || $tc').replace('$epp = 224 || $profile = lid','$epp -ge 224 || $profile = lid').replace('$epp != 224 && $profile != lid','$epp -lt 224 && $profile != lid')
s=s.replace('    local keys=(race_idle_cap up race_burst_subs race_fast_ms race_burst_busy gfxoff_fast)\n    local values=("$quiet" 55 "$burst" 50 "$threshold" 1)', '''    local keys=(race_idle_cap up race_burst_subs race_fast_ms)
    local values=("$quiet" 55 "$burst" 50)
    if [[ $(readval phx_pm_race_burst_busy) =~ ^[0-9]+$ && $(readval phx_pm_gfxoff_fast) =~ ^[01]$ ]];then
        keys+=(race_burst_busy gfxoff_fast); values+=("$threshold" 1)
    elif [[ $(readval phxs0ix_ecore_cnt) =~ ^[0-9]+$ ]];then
        return 1
    fi''')
s=s.replace('            race|race-max) mhz=0;', '''            factory)
                mhz=0;policy=0;delay=100
                if [[ $src = *Battery* ]];then mhz=1200;policy=2;delay=60;fi ;;
            race|race-max) mhz=0;''').replace('if [[ $src = *Battery* && $policy != 0','if [[ $cap != factory && $src = *Battery* && $policy != 0')
s=s.replace('        if [[ $cap = auto && $xy_profile', '''        if [[ $cap = factory && $only_panel != 1 ]]; then
            hw=$(readval phxfb1_hw)
            if [[ ! $hw =~ ^[0-9]+$ ]] || ((hw & 0x333));then cap=max;fi
        fi
        if [[ $cap = auto && $xy_profile''')
s=s.replace('    if ((elapsed>=60)) && pmset','    low_power=0\n    if ((elapsed>=60)) && pmset').replace('; then epp=224; fi\n    now=', '; then epp=224;low_power=1; fi\n    now=').replace('    # The HPT has no Wujie', '    if [[ $profile = lid || $low_power = 1 ]] && ((epp<224));then epp=224;fi\n    # The HPT has no Wujie')
s=s.replace('        xy_burst\n', '''        if [[ $profile = lid || $low_power = 1 ]] && [[ $cap == max || $cap == race-max || $cap == factory ]];then cap=eco;fi
        xy_burst
''')
assert 'keys+=(race_burst_busy' in s and 'low_power=1' in s
p=d/'phxcppcd.sh';p.write_text(s);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
shutil.copy(old/'r20-policy.py',d/'r20-policy.py')
if sys.argv[1:]==['--scripts']:sys.exit()
u.signed(d/u.app.name);manifest=d/'app-manifest.json';manifest.write_text(json.dumps(u.fingerprint(d/u.app.name),sort_keys=True))
s=(old/'update.py').read_text().replace("('R34',None)","('R34','06b2f88c68c0e21b91dda05625f4c7e5d277ed2567354951dad6c0fa42271c4f'),('R35',None)").replace('Xingyao-R34','Xingyao-R35').replace('R29/app-manifest','R34/app-manifest').replace('758c1bab04979090273483409a107f64c2e2b71f6be862dc6e30b5de6c4ffdf7',u.sha(old/'app-manifest.json')).replace("root/'R28/payload'","root/'R34'").replace("if active and dst.name=='phxcppcd.sh':src=d/dst.name", "if dst.name=='phxcppcd.sh':src=(d if active else root/'R34')/dst.name").replace("'R34 verified'","'R35 verified'").replace("print('R34',action", "print('R35',action")
compile(s,'update.py','exec');(d/'update.py').write_text(s)
a=(old/'audit.py').read_text().replace('R34/app-manifest','R35/app-manifest').replace(u.sha(old/'app-manifest.json'),u.sha(manifest)).replace('R34 active','R35 active');compile(a,'audit.py','exec');(d/'audit.py').write_text(a)
local=(old/'Local.command').read_text().replace('R34 · 备份并更新控制中心和调度策略','R35 · 备份更新调度服务和控制中心，重新加载调度服务').replace('exec /usr/bin/python3 -IB update.py "$2"', '''/usr/bin/python3 -IB update.py "$2"
if [[ "$2" == install && $(sysctl -n debug.phxfb_bl_dark) == 0 && $(sysctl -n debug.phx_pm_state) == 1 && $(sysctl -n debug.phx_hang_kills) == 0 && $(sysctl -n debug.nvaccel_iop_fail) == 0 && $(sysctl -n debug.phxfb_zc_faults) == 0 && ! -s /Users/Shared/gpu/ctl/repair ]];then
 launchctl kickstart -k system/local.phxcppcd
fi''');(d/'Local.command').write_text(local);(d/'Local.command').chmod(0o700)
sp.run(['bash','-n',d/'Local.command'],check=True)
(d/'SHA256SUMS').write_text(''.join(u.sha(d/n)+'  '+n+'\n' for n in ['update.py','audit.py','app-manifest.json','phxcppcd.sh','r20-policy.py','Local.command']))
