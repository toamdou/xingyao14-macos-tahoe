"""Produce the P916F runtime on top of the sealed R32/R28 sources."""
from pathlib import Path as P
import hashlib,subprocess as sp
root=P(__file__).resolve().parents[4];out=root/'R34';out.mkdir(exist_ok=True)
def source(name,digest):
 b=(root/name).read_bytes();assert hashlib.sha256(b).hexdigest()==digest;return b.decode()
s=source('R32/payload/phxcppcd.sh','3c1d4ed34c201697ff69fc749628b4c8cc3444a8498c2f4e639e8e4ab309daab')
def sub(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
sub('if [[ $1 == 2 && $2 == 2 && $3', 'if [[ $1 == 2 && $3')
sub('    case $5 in\n      auto|\'\') case $4 in eco) cnt=2;cap=84;; auto) cnt=1;cap=108;; esac;;','''    if [[ $2 != 2 ]]; then echo "0 0 $fg $normal";return;fi
    case $5 in
      auto|'') cnt=2;cap=108;;
      2-nom) cnt=2;;''')
sub('$want == 2 && $choose == 2 && $(readval phxs0ix_clpc) == 2 && $(readval phxs0ix_choose_cpu) == 2 &&', '$want == 2 && $(readval phxs0ix_clpc) == 2 &&')
sub(' plan=$(xy_policy "$live" "$choose"',' local steering=1\n if [[ $choose == 2 && $(readval phxs0ix_choose_cpu) == 2 ]]; then steering=2;fi\n plan=$(xy_policy "$live" "$steering"')
sub('if [[ $(readval phxs0ix_clpc) =~ ^[12]$ ]]','if [[ $(readval phxs0ix_clpc) =~ ^[012]$ ]]')
sub('        if [[ $healthy = 1 && $tier', '''        case $tier in balanced|2) tier=auto;; esac
        if [[ $tier == 0 && $mode != epp\\ * ]]; then want=0;fi
        if [[ $healthy = 1 && $tier''')
sub('        choose=1\n        if [[ $dynamic = 1 && ( ! -e $ctl/choose-cpu || $(getctl choose-cpu) = auto ) ]]; then choose=2; fi\n        if [[ $(readval phxs0ix_choose_cpu) =~ ^[12]$','''        choose=1
        steering=$(getctl choose-cpu)
        if [[ $steering == 0 ]];then choose=0
        elif [[ $healthy = 1 && $epp != 224 && $profile != lid && ! -e $ctl/r15-static && ( ! -e $ctl/choose-cpu || $steering == auto || $steering == 2 ) ]];then choose=2;fi
        if [[ $(readval phxs0ix_choose_cpu) =~ ^[012]$''')
sub('    if [[ $dynamic = 0 && $last != "$epp" ]]','    if [[ $dynamic = 0 && ( $last != "$epp" || $woke == 1 ) ]]')
sub('        if [[ $tier = "$last_policy" && $woke = 0 ]] || apply_clpc "$tier";', '''        if [[ $tier = "$last_policy" && $woke = 0 && $(readval phxs0ix_clpc) = 2 ]] || apply_clpc "$tier";''')
sub('    [[ $(readval phxs0ix_clpc_idle_epp_ac) = -1 && $(readval phxs0ix_clpc_idle_epp_dc) = -1 ]]','''    verify_clpc "${args[@]}" debug.phxs0ix_clpc_idle_epp_ac=-1 debug.phxs0ix_clpc_use_task_qos=2 debug.phxs0ix_clpc_rt_cstate=1 debug.phxs0ix_choose_pack=1 debug.phxs0ix_choose_bg_smt=1
}
verify_clpc(){
    local key list=() actual expected=''
    for key in "$@";do list+=("${key%=*}"); expected+="${key#*=} ";done
    actual=$(sysctl -n "${list[@]}") || return 1
    [[ ${actual//$'\\n'/ } == "${expected% }" ]]''')
# Keep GPU writes outside the entire startup protection period. Withhold the battery cap
# for the first healthy desktop interval, only on cold boot and only at safe temperatures.
sub('last_policy=\'\'; last_watch=', '''burst_end=0; burst_done=0
xy_burst(){
    if [[ $woke == 1 || $src != *Battery* || $cap != race || $profile == lid || $epp == 224 || $tc -le 0 || $tc -ge 75 || $only_panel != 1 || $elapsed -ge 180 ]];then burst_done=1;fi
    if ((burst_done==0));then
        if ((burst_end==0));then burst_end=$((elapsed+60));fi
        if ((elapsed < burst_end));then cap=race-max;else burst_done=1;fi
    fi
}
last_policy=''; last_watch=''')
sub('        case "$cap" in\n            race|race-max)', '''        xy_burst
        case "$cap" in
            race|race-max)''')
sub('if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(readval phx_pm_state) = 1 && $(readval phx_hang_kills) = 0 && $(readval nvaccel_iop_ok)', 'if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(readval phx_pm_state) = 1 && $(readval phx_hang_kills) = 0 && $(readval nvaccel_iop_fail) = 0 && $(readval phxfb_zc_faults) = 0 && $(readval nvaccel_iop_ok)')
sub('    if [[ $healthy = 1 && ! -d $G/.run/hdmid.lock', '''    if ((elapsed>=90)) && [[ $healthy != 1 && $burst_end != 0 ]];then burst_done=1;fi
    if [[ $healthy = 1 && ! -d $G/.run/hdmid.lock''')
sub('if [[ "$policy:$mhz:$delay" != "$last_gpu" || $(readval phx_pm_mode) != "$policy" ]]','if [[ "$policy:$mhz:$delay" != "$last_gpu" || $(readval phx_pm_mode) != "$policy" || $(readval phx_pm_gfx_max) != "$mhz" || $(readval phx_pm_gfxoff_delay_ms) != "$delay" ]]')
p=out/'phxcppcd.sh';p.write_text(s);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
s=source('R28/payload/r20-policy.py','3f8bff9dc38d2f0f59e36df6e5418db37f36451061f363926112796abf0f67df')
sub("'sprint','eco','off'","'sprint','eco','off','1','0'")
sub("'auto' if v!='off' else 'off'","'auto' if v in ('auto','eco','sprint') else ('0' if v=='0' else '1')")
sub("'2','2-eco'","'2','2-eco','2-nom'");sub("('auto','off')","('auto','off','0','1')")
compile(s,'r20-policy.py','exec');(out/'r20-policy.py').write_text(s)
