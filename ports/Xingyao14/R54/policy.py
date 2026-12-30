from pathlib import Path as P
import subprocess as sp,hashlib,shutil
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R54';g=P('/Users/Shared/gpu');p=g/'r20-policy.py'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f19e036845ad948bdad7832f8ff0707ae137d681fe012c004304d371e95525ba'
shutil.copy2(p,d/'tmp/prior.py')
a=p.read_text().replace('def plan(kind,v):', '''PRESETS.update(quiet=('cool','eco','0','eco','auto'),adaptive=('adaptive','auto','1','auto','auto'))
def eligible():
 out=sp.check_output(['/usr/sbin/sysctl','-n','debug.xy47_ftvl','debug.phx_pm_soc_temp','debug.phxfb_bl_dark','debug.phx_pm_state','debug.phx_hang_kills','debug.nvaccel_iop_fail'],text=True).split()
 return len(out)==6 and out[0]=='2' and 0<int(out[1])<7500 and out[2:]==['0','1','0','0'] and 'AC Power' in sp.check_output(['/usr/bin/pmset','-g','batt'],text=True)
def plan(kind,v):
 if kind=='key-idle' and v in ('0','5','15','30','60','300'):return {'key-idle':v}''').replace(" if sys.argv[1]=='sleep'", " if sys.argv[1:]==['preset','perf'] and not eligible():sys.exit('请接电并确认 Fn+X 性能档与温度')\n if sys.argv[1]=='sleep'")
compile(a,'policy','exec');(d/p.name).write_text(a)
a=(r/'R47/phxcppcd.sh').read_text();assert a==(g/'phxcppcd.sh').read_text()
fn='''xy54_tier(){
    if ((tc<=0 || tc>=85 || !healthy || low_power==1)) || [[ $profile == lid ]]; then xy54_hot=1
    elif ((tc<75));then xy54_hot=0;fi
    if [[ $tier == sprint && ( $profile != performance || $ac != 1 ) ]];then tier=auto;fi
    if [[ $tier == auto && $xy_profile == adaptive && ( $ac != 1 || $profile == balanced && $tc -ge 75 ) ]];then tier=eco;fi
    if [[ $tier =~ ^(auto|sprint)$ && ${xy54_hot:-0} == 1 ]];then tier=eco;fi
}
xy54_cap(){
    if [[ $cap == max && ( $ac != 1 || $profile != performance ) ]];then cap=auto;fi
    if [[ ${xy54_hot:-0} == 1 || ( $xy_profile == adaptive && $tier == eco ) ]]; then
        case $cap in max|race|race-max|auto) cap=eco;;esac
    fi
}
'''
a=a.replace('    dynamic=0; tc=0; healthy=0','    dynamic=0; tc=0; healthy=0; ac=0; tier=off').replace('    if [[ $clpc_now =~', '    xy54_idle\n    if [[ $clpc_now =~').replace('xy_burst(){',fn+(s/'idle.sh').read_text()+'xy_burst(){').replace('        case $tier in balanced|2) tier=auto;; esac','        case $tier in balanced|2) tier=auto;; esac\n        xy54_tier').replace('        xy_burst\n','        xy54_cap\n        xy_burst\n');assert a.count('xy54_cap')==2
p=d/'phxcppcd.sh';p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
sp.run(['bash','-seu'],input=fn+'''healthy=1;low_power=0;profile=performance;ac=1;tc=60;tier=sprint;cap=max;xy_profile=balanced
xy54_tier;xy54_cap;[[ $tier:$cap == sprint:max ]]
ac=0;xy54_tier;xy54_cap;[[ $tier:$cap == auto:auto ]]
xy_profile=adaptive;xy54_tier;xy54_cap;[[ $tier:$cap == eco:eco ]]
ac=1
for tc in 85 80 0 75 74;do tier=auto;cap=race;xy54_tier;xy54_cap; if ((tc==74));then [[ $tier:$cap == auto:race ]];else [[ $tier:$cap == eco:eco ]];fi;done
''',text=True,check=True)
