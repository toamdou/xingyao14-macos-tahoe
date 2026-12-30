from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R58';tmp=d/'tmp';before=root/'R42/tmp';base=src.parent/'R28/src';os.environ['TMPDIR']=str(tmp);prior=root/'R56/tmp'
(tmp/'Wake').mkdir(exist_ok=True)
for f in ['link.c','lid.h','Wake/panel.h','xywake.c']:
 a=(prior/f).read_text()
 if f=='xywake.c':
  a=a.replace('flag("PhxAMDFB",CFSTR("XY48Panel"))!=1 || get("debug.phx_pm_state")!=1 ||','flag("PhxAMDFB",CFSTR("XY48Panel"))!=1 || get("debug.phx_wake_fence_ok")!=3 ||').replace('requested55 || display,safeRuntime() && get("debug.phx_pm_state")==1','requested55 || display,safeRuntime()').replace('fence>0 && (fence&1)', 'fence==3').replace('    if(!issued55 || (frames==first55', '''    // A healthy scanout can be revealed independently of metrics. Never force modes on a failed SMU.
    if(get("debug.phx_pm_state")!=1 || frames<first55)return;
    if(!issued55 || (frames==first55''').replace('    observed55=current;', '''    if(get("debug.phx_hang_kills")!=0 || get("debug.nvaccel_iop_fail")!=0)return;
    observed55=current;''')
  a=a.replace('        else if(pendingWake && cycle>=0','        else if(pendingWake && !xy48valid && cycle>=0')
 if f=='link.c':a=a.replace('put51("debug.phx_pm_dcn_s0i3",3);','put51("debug.phxs0ix_oshint",0);put51("debug.phx_pm_dcn_s0i3",0);')
 (tmp/f).write_text(a)
b=(src.parent/'R47/wake.py').read_text();exec(b[b.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',tmp/'link.c','-Wno-unused-function',"))
b=(src.parent/'R55/testwake.py').read_text().replace('R55/wake/tmp','R58/tmp').replace('dcn_s0i3"))return 3','dcn_s0i3"))return 0').replace('frameAt=12000;gpuAt=6000;', 'frameAt=mode>=12?650:12000;gpuAt=mode>=12?350:6000;').replace('if(mode==0||mode==1||mode==10)assert','if(mode==12||mode==13||mode==14)assert(!pairs && revealed==1);else if(mode==0||mode==1||mode==10)assert').replace('range(12)','range(20)')
b=b.replace('static int fence=3,','static int telemetry=1,iopFail=0,fence=3,').replace(' if(strstr(k,"fence_ok"))return fence;', ' if(strstr(k,"iop_fail"))return iopFail;if(strstr(k,"pm_state"))return telemetry;if(strstr(k,"fence_ok"))return fence;').replace(' clockms=0;count++;',''' clockms=0;count++;
 if(mode==13)telemetry=-1;if(mode==14)telemetry=-5;if(mode==15)fence=1;if(mode==16){telemetry=-1;frameAt=99999;}
 if(mode==17)iopFail=1;if(mode==18)closed=1;if(mode==19)count--;''')
exec(b)
