"""Run the whole R36 daemon against isolated fake counters and a virtual clock."""
from pathlib import Path as P
import tempfile,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R36'
s=(d/'zcperm.sh').read_text()
s=s.replace('/Users/Shared/gpu','${sandbox}').replace('/var/run/xy101.trial','${sandbox}/lease').replace('/var/log/xingyao-zcperm.log','${sandbox}/log').replace('/var/db/','${sandbox}/')
s=s[:s.index('val(){')]+'''tick=0
sleep(){ tick=$((tick+1)); if ((tick>24));then failed=0; finish;fi; }
date(){ echo $((1000+tick*5)); }
sysctl(){
 case "$2" in
 kern.bootargs) echo xyphx=74;; kern.bootsessionuuid) echo boot;;
 debug.phxfb_zerocopy=*) echo "${2#*=}" > "$sandbox/live";; *) return 1;; esac
}
val(){
 case "$1" in
 phxfb_zerocopy) cat "$sandbox/live";; phx_pm_state) echo 1;;
 phxfb_bl_dark) if [[ $caseid == dark && $tick -gt 1 ]]; then echo 1;else echo 0;fi;;
 phx_ring_diag) echo "gfx(r=1 pend=1 wptr=123 done=101 f=$f old=100/v8) cmp(r=1 pend=0 f=0)";;
 nvaccel_iop_ok) echo 77;;
 phxfb_zc_faults|phx_hang_kills|nvaccel_iop_fail) if [[ $1 == "$caseid" && $tick -ge 2 ]];then echo 1;else echo 0;fi;;
 *) echo 0;;esac
}
'''+s[s.index('say(){'):]
s=s[:s.index('desktop(){')]+'desktop(){ return 0; }\n'+s[s.index('ready(){'):]
assert '/var/' not in s and '/Users/Shared' not in s and '/usr/sbin/sysctl' not in s
for k,f,trip in [('retired',100,False),('retired-later',102,False),('dark',99,False),('stuck',99,True),('phxfb_zc_faults',100,True),('phx_hang_kills',100,True),('nvaccel_iop_fail',100,True)]:
 with tempfile.TemporaryDirectory(dir=d/'tmp') as t:
  p=P(t);(p/'live').write_text('0\n');sp.run(['/bin/bash','-s'],input=s,text=True,env={'sandbox':t,'caseid':k,'f':str(f)},timeout=8,check=True)
  log=(p/'log').read_text();assert 'enabled pid=' in log and (p/'zcperm-disable').exists()==trip and not (p/'lease').exists() and (p/'live').read_text().strip()=='0',(k,log)
  if k=='stuck':assert 'intervals=12' in log and 'unfinished graphics fence' in log
print('7 isolated end-to-end daemon cases passed')
