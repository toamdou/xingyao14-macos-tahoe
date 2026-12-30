from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R50';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp);prev=root/'R48/tmp';before=root/'R42/tmp';base=src.parent/'R28/src'
shutil.copytree(prev/'Wake',tmp/'Wake',dirs_exist_ok=True)
a=(root/'R49/tmp/xywake.c').read_text()
def edit(old,new):
 global a
 assert a.count(old)==1,old
 a=a.replace(old,new)
edit('    if(++ticks>=32) finish();','''    // A maintenance wake is not the end of a lid-close session. Bound the
    // assertion independently. Keep watching for a real input or lid edge.
    if(++ticks>=32){
        if(powered){finish();return;}
        if(aid){IOPMAssertionRelease(aid);aid=0;}
        ticks=0;
    }''')
edit('    if(!powered && now<=cycle) return;', '''    if(!powered && now<=cycle) return;
    static int lastCycle=-1,lastLid=-1;
    if(!powered && !aid){
        int currentLid=lid();
        if(now==lastCycle && currentLid==lastLid)return;
        lastCycle=now;lastLid=currentLid;
        if(currentLid!=0)return;
        requested=0;ticks=0;
    }''')
edit('        int first=get(','''        const int pendingWake=panelPending;
        int first=get(''')
edit('if(armed && get("debug.phxs0ix_sleeps")>cycle)', 'if(pendingWake && cycle>=0 && get("debug.phxs0ix_sleeps")>cycle)')
edit('powered=1; restore();','powered=1; ticks=0; restore();')
(tmp/'xywake.c').write_text(a)
a=(src.parent/'R47/wake.py').read_text();exec(a[a.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',prev/'link.c','-Wno-unused-function',"))
