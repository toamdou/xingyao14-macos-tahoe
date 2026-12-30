from pathlib import Path as P
import re,os,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R35';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
exec((src.parent/'R34/test.py').read_text().replace("d=root/'R34'","d=root/'R35'"))
s=(d/'phxcppcd.sh').read_text()
fns='\n'.join(re.search('^'+n+r'\(\)\{.*?^\}',s,re.S|re.M)[0] for n in ['xy_burst','race_policy','apply_race'])
body=s[s.index('        cap=$(getctl gpu-cap)'):s.index('        if [[ "$policy:$mhz:$delay"')]
assert 'sysctl' not in body
mock='''set -eu
getctl(){ if [[ $1 == gpu-cap ]];then echo "$opt";else echo 1;fi; }
readval(){ echo 1; }
ctl=/dev/null;profile=balanced;xy_profile=balanced;epp=208;low_power=0;elapsed=500;tc=55;woke=0;only_panel=1;burst_done=1;burst_end=0
pick(){
'''+body+'''
 echo "$policy $mhz $delay"
}
for src in 'AC Power' 'Battery Power';do
 for opt in factory race race-max silent eco max;do pick;done
done
low_power=1;opt=max;pick
'''
result=sp.check_output(['bash','-s'],input=fns+'\n'+mock,text=True).splitlines()
assert result==['0 0 100','3 0 30','3 0 30','1 800 50','2 1200 60','0 2700 100','2 1200 60','3 1500 10','3 0 30','1 800 40','2 1200 40','0 2700 100','2 1200 40'],result
c=tmp/'rank.cpp';c.write_text('''#include "phx_clpc_policy.h"
#include <cassert>
int main(){uint8_t hi[]={196,196,202,202,220,220,208,208,214,214,232,232,226,226,232,232};
assert(phx_clpc_compute_ecore_mask(hi,16,1)==3);assert(phx_clpc_compute_ecore_mask(hi,16,2)==15);
hi[0]=hi[1]=240;assert(phx_clpc_compute_ecore_mask(hi,16,2)==204);}
''')
sp.run(['clang++','-std=c++17','-fsanitize=address,undefined','-I'+str(root/'R28/src/idle'),c,'-o',tmp/'rank'],check=True);sp.run([tmp/'rank'],check=True)
print('13 GPU modes and H255 7+1/6+2/changed rankings passed')
