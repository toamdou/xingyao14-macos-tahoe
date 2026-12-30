from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R56';tmp=d/'tmp';before=root/'R42/tmp';base=src.parent/'R28/src';os.environ['TMPDIR']=str(tmp);prior=root/'R55/wake/tmp'
(tmp/'Wake').mkdir(exist_ok=True)
for f in ['link.c','lid.h','Wake/panel.h','xywake.c']:
 a=(prior/f).read_text().replace('get("debug.phx_pm_dcn_s0i3")==3','get("debug.phx_pm_dcn_s0i3")==0').replace('get("debug.phx_pm_dcn_s0i3")!=3','get("debug.phx_pm_dcn_s0i3")!=0')
 if f=='xywake.c':
  a=a.replace('if(!issued55){first55=frames;restore();resumeExt();}', '''if(first55<0){first55=baseline;restore();resumeExt();}
    // A progressing head needs no forced mode nesting. Sample before acting.
    if(!issued55 && delay<2)return;''').replace('if(issued55 && frames>first55 && display && get("debug.phxfb_bl_dark")==0){','if(frames>first55){\n        if(!display || get("debug.phxfb_bl_dark")!=0)return;')
 (tmp/f).write_text(a)
b=(src.parent/'R47/wake.py').read_text();exec(b[b.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',tmp/'link.c','-Wno-unused-function',"))
b=(src.parent/'R55/testwake.py').read_text().replace('R55/wake/tmp','R56/tmp').replace('dcn_s0i3"))return 3','dcn_s0i3"))return 0').replace('frameAt=12000;gpuAt=6000;', 'frameAt=mode==12?650:12000;gpuAt=mode==12?350:6000;').replace('if(mode==0||mode==1||mode==10)assert','if(mode==12)assert(!pairs && revealed==1);else if(mode==0||mode==1||mode==10)assert').replace('range(12)','range(13)');exec(b)
