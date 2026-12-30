from pathlib import Path as P
import os,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R47';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
base=src.parent/'R28/src';before=root/'R42/tmp';p=root/'R44/tmp/xywake.c'
a=p.read_text().replace('xyPin(b,0) ||','get("debug.xy47_key")==1 || xyPin(b,0) ||')
(tmp/'Wake').mkdir(exist_ok=True)
f=base/'Wake/panel.h';b=f.read_text().replace('    int base=get("debug.nvaccel_iop_ok");','''    if(!slept && get("debug.phx_deep_idle_wakes")<=prevGpuWakes)return;
    if(gpuSleeping() || get("debug.phx_pm_state")!=1 || get("debug.phx_hang_kills")!=0)return;
    int base=get("debug.nvaccel_iop_ok");
    if(base<0)return;''')
(tmp/'Wake/panel.h').write_text(b)
a=a.replace('        if(!gpuSleeping() && safeRuntime())resumeExt();','''        if(!gpuSleeping() && safeRuntime())resumeExt();
        unsigned epoch=generation+1;
        int start=get("debug.nvaccel_iop_ok");
        if(armed && get("debug.phxs0ix_sleeps")>cycle) {
            for(int sec=1;sec<=4;sec*=2) dispatch_after(dispatch_time(DISPATCH_TIME_NOW,sec*NSEC_PER_SEC),dispatch_get_main_queue(),^{
                if(epoch!=generation || !safeRuntime() || gpuSleeping() || lid()!=0 || get("debug.phx_pm_state")!=1)return;
                resumeExt();
                if(start>=0 && get("debug.nvaccel_iop_ok")==start && get("debug.phxfb_bl_dark")==0 && get("debug.phxfb_zerocopy")==0) resumePair();
            });
        }''')
a=a.replace('static int liveMode(void);',r'''static void lamp(int off){
    if(off && !access("/Users/Shared/gpu/xy47-lamp-off",F_OK))return;
    if(sysctlbyname("debug.xy47_lamp",NULL,NULL,&off,sizeof(off)) && errno!=ENOENT)
        syslog(LOG_NOTICE,"xywake KBBL action=%d errno=%d",off,errno);
}
static int liveMode(void);''').replace('if(armed){pauseExt();','if(armed){lamp(1);pauseExt();').replace('cancelJoin(); panelCancel();','lamp(0);cancelJoin(); panelCancel();').replace('        panelWake();','        if(lid()==0)lamp(0);\n        panelWake();').replace('if(recover)resumePair();','if(state==4 && lid()==0 && get("debug.xy47_lamp")>0)lamp(0);\n        if(recover)resumePair();')
(tmp/'xywake.c').write_text(a)
sp.run(['clang','-O2','-Wall','-Werror','-fblocks','-DXY_PANEL_RESUME',*[ '-I'+str(i) for i in (src.parent/'R44',before,src.parent/'R42',src.parent/'R32',base/'Wake',base)],tmp/'xywake.c','-framework','IOKit','-framework','CoreFoundation','-o',d/'xywake'],check=True)
sp.run(['codesign','-fs','-',d/'xywake'],check=True);sp.run(['codesign','--verify','--strict',d/'xywake'],check=True)
