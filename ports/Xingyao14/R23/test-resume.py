from pathlib import Path as P
import subprocess as sp
s=P(__file__).with_name('zcperm.sh').read_text()
block=s[s.index('    desktop ||'):s.index('    last=$(date')].replace('/var/db/vcnboot.pending','$G/pending')
for scenario in ('transient','timeout','manual','hang','ws','dark','normal'):
 code='''set -eu
G=$(mktemp -d "$PWD/tmp/sim.XXXXXX")
trap 'rm -rf "$G"' EXIT
STATUS=$G/status;current=1;cycle=0;now=0;last=0;tick=0;live=1
say(){ :; }
lease(){ :; }
desktop(){ [[ $scenario != ws || $tick -lt 3 ]]; }
ready(){ desktop && [[ ! -e $G/pending ]]; }
val(){ case "$1" in phx_pm_state) echo 1;;phx_hang_kills) if [[ $scenario == hang && $tick -gt 3 ]];then echo 1;else echo 0;fi;;phxfb_bl_dark) if [[ $scenario == dark && $tick -lt 20 ]];then echo 1;else echo 0;fi;;*) echo 0;;esac; }
sysctl(){ live=${2#*=}; }
date(){ echo "$tick"; }
sleep(){ tick=$((tick+1)); if [[ $scenario == transient && $tick == 5 ]];then touch "$G/pending";fi; if [[ $scenario == transient && $tick == 17 ]];then rm "$G/pending";fi; if [[ $scenario == manual && $tick == 3 ]];then touch "$G/zcperm-disable";fi; if ((tick>100));then exit 9;fi; }
'''+s[s.index('resume_safe(){'):s.index('for ((i=0;')]+'''
if [[ $scenario == timeout ]];then touch "$G/pending";fi
while :;do
'''+block+'''\n break
done
echo "$live $tick"
'''
 out=sp.check_output(['/bin/bash','-c','scenario='+scenario+'\n'+code],cwd=P(__file__).resolve().parent,text=True).strip();live,tick=map(int,out.split());assert live==int(scenario in ('normal','transient','dark'))
 if scenario=='transient':assert tick>=25
 print('PASS',scenario,out)
