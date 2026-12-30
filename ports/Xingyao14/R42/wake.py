from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R42';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
s=(root/'R33/tmp/xywake.c').read_text().replace('#include <limits.h>','#include <limits.h>\n#include "wake42.h"')
s=s.replace('(w!=0xffffffff && (w&1)) || wasClosed==1','xyPin(b,0) || (xyPin(b,8) && get("debug.xy41_pad")==1) || wasClosed==1').replace('Xingyao power button or lid','Xingyao input or lid')
s=s.replace('static void power(void *ctx', '''// Only pause validated display workers. A pre-existing pause belongs to the user.
static int extfd=-1;
#define XY_OFF "/Users/Shared/gpu/hdmi/off"
static void pauseExt(void){
    if(extfd>=0 || !safeRuntime() || (access("/Users/Shared/gpu/hdmi/xy-hdmi-verified",F_OK) &&
        access("/Users/Shared/gpu/hdmi/xy-dp-verified",F_OK) && access("/Users/Shared/gpu/hdmi/xy-dp2-verified",F_OK)))return;
    extfd=open(XY_OFF,O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW|O_CLOEXEC,0600);
}
static void resumeExt(void){
    if(extfd<0)return;
    struct stat a,b;
    if(!fstat(extfd,&a) && !lstat(XY_OFF,&b) && a.st_dev==b.st_dev && a.st_ino==b.st_ino && !b.st_size)unlink(XY_OFF);
    close(extfd);extfd=-1;
}
static void power(void *ctx''').replace('if(armed)beforeSleep(); else cancelJoin();','if(armed){pauseExt();beforeSleep();} else cancelJoin();').replace('cancelJoin(); panelCancel();','cancelJoin(); panelCancel();resumeExt();').replace('        panelWake();','        panelWake();\n        if(!gpuSleeping() && safeRuntime())resumeExt();')
(tmp/'xywake.c').write_text(s)
s=(root/'R33/tmp/wake.h').read_text().replace('        os_log(OS_LOG_DEFAULT,"xywake scanout pause', '        if(!rc && get("debug.phxfb_zerocopy")==0)usleep(150000);\n        os_log(OS_LOG_DEFAULT,"xywake scanout pause');(tmp/'wake.h').write_text(s)
base=src.parent/'R28/src';(tmp/'Wake').mkdir(exist_ok=True)
s=(base/'Wake/panel.h').read_text().replace('    int base=get("debug.nvaccel_iop_ok");','''    if(gpuSleeping() || (slept && (get("debug.phx_deep_idle_wakes")<=prevGpuWakes || get("debug.phx_wake_fence_ok")<1))) {
        os_log(OS_LOG_DEFAULT,"xywake deferred display: GPU wake unconfirmed");return;
    }
    int base=get("debug.nvaccel_iop_ok");''');(tmp/'Wake/panel.h').write_text(s)
sp.run(['clang','-O2','-Wall','-Werror','-fblocks','-DXY_PANEL_RESUME','-I'+str(src),'-I'+str(src.parent/'R32'),'-I'+str(base/'Wake'),'-I'+str(base),tmp/'xywake.c','-framework','IOKit','-framework','CoreFoundation','-o',d/'xywake'],check=True)
sp.run(['codesign','-fs','-',d/'xywake'],check=True);sp.run(['codesign','--verify','--strict',d/'xywake'],check=True)
