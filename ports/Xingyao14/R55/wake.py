from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R55/wake';tmp=d/'tmp';old=root/'R51/tmp';before=root/'R42/tmp';base=src.parent/'R28/src';(tmp/'Wake').mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(tmp)
a=(old/'xywake.c').read_text();p=(old/'Wake/panel.h').read_text()
# Do not wait for the GPU on the power callback thread in retained mode.
p=p.replace('    panelCancel();','    panelCancel();\n    if(!xy48valid && get("debug.phx_pm_dcn_s0i3")==3)return;')
(tmp/'Wake/panel.h').write_text(p)
a=a.replace('static int liveMode(void);','static int liveMode(void);\nstatic int requested55;').replace('        if(now==lastCycle && currentLid==lastLid)return;', '''        if(currentLid==1)wasClosed=1;
        if(now==lastCycle && currentLid==lastLid && (requested || currentLid!=0 || get("debug.xy47_key")!=1))return;''').replace('        requested=1;', '        requested=1;requested55=1;')
a=a.replace('static void power(', (src/'recover.inc').read_text().replace('requested55,observed55','observed55')+'\nstatic void power(').replace('        finish(); cycle=', '        requested55=issued55=done55=0;observed55=first55=-1;\n        finish(); cycle=').replace('    case kIOMessageSystemWillNotSleep:', '''    case kIOMessageSystemWillPowerOn:
        if(armed && panelPending && !xy48valid){record55(-1);schedule55(generation);}
        break;
    case kIOMessageSystemWillNotSleep:
        if(!xy48valid)++generation;''').replace('        if(pendingWake && cycle>=0', '''        if(pendingWake && !xy48valid && get("debug.phx_pm_dcn_s0i3")==3){record55(-2);schedule55(epoch);}
        else if(pendingWake && cycle>=0''')
# Preserve a close that arrives between menu sleep and quiesce.
(tmp/'lid.h').write_text((src.parent/'R44/lid.h').read_text().replace('    if(prior==now', '    if(armed && now==1)wasClosed=1;\n    if(prior==now'))
a=a.replace('    if(!powered && now<=cycle) return;', '    if(!powered && now<=cycle){if(lid()==1)wasClosed=1;return;}').replace('static int requested55;', 'static int requested55;\nstatic void schedule55(unsigned);').replace('requested=1;requested55=1;', 'requested=1;\n        if(!requested55 && !powered && !xy48valid)schedule55(generation);\n        requested55=1;').replace('if(armed && panelPending && !xy48valid)', 'if(armed && panelPending && !xy48valid && !requested55)')
(tmp/'xywake.c').write_text(a);shutil.copy2(old/'link.c',tmp/'link.c')
b=(src.parent/'R47/wake.py').read_text();exec(b[b.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',tmp/'link.c','-Wno-unused-function',"))
a=(root/'R54/r18-power.sh').read_text().replace('  board) dcn=127; vcn=1; d3=64;;','  board) dcn=3; vcn=0; d3=0;; # quarantine full panel teardown after failed wake')
(d/'r18-power.sh').write_text(a);sp.run(['bash','-n',d/'r18-power.sh'],check=True)
