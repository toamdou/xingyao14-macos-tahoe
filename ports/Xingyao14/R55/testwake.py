from pathlib import Path as P
import os,subprocess as sp
s=P(__file__).resolve().parent;t=s.parents[3]/'R55/wake/tmp';os.environ['TMPDIR']=str(t)
a=(t/'xywake.c').read_text();p=(t/'Wake/panel.h').read_text()
h=(s.parent/'R52/sim.h').read_text().replace('#include "timeline.h"','static int fence=3,wrangler=4,stage=0,blank=1,revealed,unsafe;').replace(' if(strstr(k,"sleeps"))',' if(strstr(k,"fence_ok"))return fence;if(strstr(k,"wake_stage"))return stage;if(strstr(k,"zc_faults"))return 0;\n if(strstr(k,"sleeps"))').replace('"dcn_s0i3"))return 127','"dcn_s0i3"))return 3').replace('#define flag(...) 1','#define flag(c,k) (strstr(#k,"Blanked")?blank:1)').replace('#define safeRuntime() 1','#define safeRuntime() (!unsafe)').replace('#define retained(...) ((void)0)','#define retained(...) (revealed++,blank=0)').replace('kIOMessageCanSystemSleep,','kIOMessageSystemWillPowerOn,kIOMessageCanSystemSleep,')
h+='\n#define numberFor(...) wrangler\n#define record55(x) ((void)0)\n'
h+=p[p.index('static int xy48valid'):p.index('static int gpuSleeping')]+p[p.index('#include "resume.h"'):]
h+=a[a.index('static int requested55;'):a.index('#include "wake.h"')]+a[a.index('static int observed55'):a.index('static void record55')]+a[a.index('static int ready55'):a.index('#include <notify.h>')]
h+='''
int main(int argc,char**argv){
 int mode=atoi(argv[1]);clockms=-1;frameAt=12000;gpuAt=6000;closed=0;
 power(0,0,kIOMessageSystemWillSleep,0);
 if(mode==1){closed=1;check(0,0);closed=0;wrangler=0;}
 clockms=0;count++;if(mode==2)wrangler=0;if(mode==3)closed=1;if(mode==4)fence=0;if(mode==5)stage=-1;if(mode==6)unsafe=1;if(mode==7)gpuAt=99999;if(mode==8)frameAt=99999;
 if(mode==10){wrangler=0;check(0,0);key=1;}
 check(0,0);if(mode!=10)power(0,0,kIOMessageSystemWillPowerOn,0);
 if(mode==0 || mode==11)power(0,0,kIOMessageSystemHasPoweredOn,0);
 if(mode==9)generation++;
 run(7000);if(mode==1||mode==10){assert(requests==1);wrangler=4;}
 if(mode==11){count++;frameAt=99999;}
 run(20000);assert(pairs<=3);
 if(mode==0||mode==1||mode==10)assert(pairs && revealed==1);
 else if(mode==8||mode==11)assert(pairs && !revealed);
 else assert(!pairs && !revealed);
 printf("test %d pairs=%d reveal=%d\\n",mode,pairs,revealed);
}
'''
(t/'test.c').write_text(h);sp.run(['clang','-fblocks','-I',s.parent/'R42','-I',s.parent/'R28/src/Wake',t/'test.c','-o',t/'test'],check=True)
for i in range(12):sp.run([t/'test',str(i)],check=True)
