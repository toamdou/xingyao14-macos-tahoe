from pathlib import Path as P
import subprocess as sp,os,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R49';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp);prev=root/'R48/tmp';before=root/'R42/tmp';base=src.parent/'R28/src'
(tmp/'Wake').mkdir(parents=True,exist_ok=True)
shutil.copyfile(prev/'Wake/panel.h',tmp/'Wake/panel.h')
a=(prev/'xywake.c').read_text().replace('static void power(','''static long long numberFor(const char *,CFStringRef,CFStringRef);
'''+(src/'retained.h').read_text()+'''\nstatic void power(''').replace('        panelWake();','''        int first=get("debug.nvaccel_iop_ok");
        panelWake();''').replace('            for(int sec=1;sec<=4;', '''            for(int wait=1;wait<=8;wait*=2)dispatch_after(dispatch_time(DISPATCH_TIME_NOW,wait*NSEC_PER_SEC),dispatch_get_main_queue(),^{retained(epoch,first,wait);});
            for(int sec=1;sec<=4;''')
assert a.count('retained(epoch,first,wait)')==1
(tmp/'xywake.c').write_text(a)
a=(src.parent/'R47/wake.py').read_text();exec(a[a.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',prev/'link.c','-Wno-unused-function',"))
