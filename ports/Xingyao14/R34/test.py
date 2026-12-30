from pathlib import Path as P
import subprocess as sp,runpy,itertools,re,tempfile
root=P(__file__).resolve().parents[4];d=root/'R34';s=(d/'phxcppcd.sh').read_text();u=(root/'R27/Wujie/scripts/macos/phxcppcd.sh').read_text()
plan=runpy.run_path(str(d/'r20-policy.py'))['plan']
funcs='\n'.join(re.search('^'+n+r'\(\)\{.*?^\}',s,re.S|re.M)[0] for n in ['xy_policy','xy_burst','race_policy','apply_clpc','verify_clpc'])
cmds=['set -eu',funcs];cases=0
for live,steer,power,tier,key in itertools.product([1,2],[0,1,2],['AC','Battery'],['auto','eco','sprint','1','0'],['auto','0','1','2','2-eco','2-nom']):
 assert plan('ecore',key)=={'ecore':key} and plan('clpc',tier)['clpc']==tier
 active=live==2 and power=='Battery' and tier in ('auto','eco','sprint')
 fg={'auto':'180 152','eco':'168 145'}.get(tier,'0 0') if active else '0 0'
 cluster={'0':'0 0','1':'1 108','2-eco':'2 84','2-nom':'2 0'}.get(key,'2 108') if active and steer==2 else '0 0'
 cmds.append(f'''[[ $(xy_policy {live} {steer} '{power} Power' {tier} {key}) == '{cluster} {fg}' ]]''');cases+=1
for tier,idx in [('auto',2),('sprint',0),('eco',1)]:
 keys=['epp_'+group+'_'+src for src in ('ac','dc') for group in ('rt','fg','norm','util','bg')]
 vals=[int(re.findall('debug.phxs0ix_clpc_'+k+r'=(\d+)',u)[idx]) for k in keys]
 assert list(map(int,re.search(tier+r'\) values=\((.*?)\)',s)[1].split()))[:10]==vals
cmds.append('''sysctl(){ local k; if [[ $1 == -w ]];then shift; for k in "$@";do printf -v "${k%%=*}" '%s' "${k#*=}";done;else shift;for k in "$@";do echo "${!k}";done;fi; }
for tier in auto sprint eco;do apply_clpc "$tier";done
sysctl(){ echo 999; }
if apply_clpc auto;then exit 7;fi
reset(){ src='Battery Power';woke=0;cap=race;profile=balanced;epp=208;tc=49;only_panel=1;elapsed=94;burst_end=0;burst_done=0; }
reset;xy_burst;race_policy;[[ $mhz:$quiet:$delay == 0:1400:30 ]]
cap=race;elapsed=154;xy_burst;race_policy;[[ $mhz:$quiet:$delay == 1500:1000:10 ]]
for k in 'woke=1' 'tc=75' 'tc=0' 'profile=lid' 'epp=224' 'only_panel=0' 'elapsed=180' 'cap=eco';do reset;export "$k";xy_burst;[[ $burst_done == 1 ]];done'''.replace('debug.','debug_'))
sp.run(['bash','-s'],input='\n'.join(cmds).replace('debug.','debug_'),text=True,check=True)
print(cases,'CPU schedules, 30 upstream EPP values, readback failure and guarded GPU burst passed')
