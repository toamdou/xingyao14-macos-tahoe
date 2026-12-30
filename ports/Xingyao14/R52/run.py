from pathlib import Path as P
import os,subprocess as sp,re
s=P(__file__).resolve().parent;r=s.parents[3];t=r/'R52/tmp';t.mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(t)
log=sp.check_output(['pmset','-g','log'],text=True)
w=[int(v) for h,v in re.findall(r'^2026-12-30 (\d+:\d+:\d+) .*?DarkWake from .*? (\d+) secs',log,re.M) if '17:28:28'<=h<='19:51:23']
z=P('/Users/Shared/gpu/r20-wakes.log').read_text();z=z[z.index('2026-12-30T17:29'):];pm=list(map(int,re.findall('debug.phxs0ix_pm1_sts_wake: (\\d+)',z)))[:54]
assert len(pm)==len(w)==54
(t/'timeline.h').write_text('static int span[]={'+','.join(map(str,w))+'},bits[]={'+','.join(map(str,pm))+'};\n')
print('DarkWake seconds',sum(w),'count',len(w),flush=True)
a=(r/'R51/tmp/xywake.c').read_text();p=(r/'R51/tmp/Wake/panel.h').read_text()
b='#include "sim.h"\n'+p[p.index('static int xy48valid'):p.index('static int gpuSleeping')]+p[p.index('#include "resume.h"'):]+a[a.index('static void check('):a.index('#include "wake.h"')]+a[a.index('static void power('):a.index('#include <notify.h>')]+(s/'main.inc').read_text()
for candidate in (0,1):
 print('offline candidate' if candidate else 'R51',flush=True)
 if candidate:
  i=b.index('static void panelWake(');j=b.index('    if(gpuSleeping() ||',i)
  b=b[:i]+(s/'retry.inc').read_text()+b[i:j]+"""    if(xy48valid){
        restored=tried=0;retryBase=-1;
        retryPanel(generation,0);
        unsigned epoch=generation+1;
        for(int w=1;w<=16;w++)dispatch_after(dispatch_time(0,w*NSEC_PER_SEC),dispatch_get_main_queue(),^{retryPanel(epoch,w==16);});
        return;
    }
"""+b[j:]
  b=b.replace('if(now==lastCycle && currentLid==lastLid)return;', 'if(now==lastCycle && currentLid==lastLid && (requested || currentLid!=0 || get("debug.xy47_key")!=1))return;')
 (t/'sim.c').write_text(b);sp.run(['clang','-fblocks','-I',t,'-I',s,'-I',s.parent/'R42','-I',s.parent/'R28/src/Wake',t/'sim.c','-o',t/'sim'],check=True)
 for args in [(54,680,0,0),(180,680,0,0),(270,680,0,0),(54,680,0,1),(54,680,0,2),(54,680,0,3),(54,6500,0,0),(54,12000,0,0),(54,4000,3000,0),(54,680,0,4),(54,680,0,5),(54,6500,0,6),(54,6500,0,7),(54,680,0,8),(0,680,0,9),(54,7500,6000,0),(54,99999,0,0)]:sp.run([t/'sim',*map(str,args),str(candidate)],check=True)
