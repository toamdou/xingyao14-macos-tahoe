from pathlib import Path as P
import os,hashlib,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R44';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
base=src.parent/'R28/src';before=root/'R42/tmp';p=before/'xywake.c'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='fd5f093e8da63e0931795e9e63ad9c33fe1e4bb8ba962c69d9f9c3bdbf563bd1'
s=p.read_text().replace('static void check(CFRunLoopTimerRef','static int liveMode(void);\nstatic void check(CFRunLoopTimerRef').replace('|| wasClosed==1','|| (wasClosed==1 && !(liveMode()&8))').replace('int main(void){','''#include "lid.h"
int main(int argc,char **argv){
    if(argc==4 && !strcmp(argv[1],"--action"))return changeMode(argv[2],argv[3]);
    if(argc==2 && !strcmp(argv[1],"--status")){printf("saved=%d active=%d lid=%d\\n",savedMode(),liveMode(),lid());return 0;}
    if(argc!=1)return 64;''').replace('    watchDisplay();','    watchDisplay();watchLid(port);')
(tmp/'xywake.c').write_text(s)
sp.run(['clang','-O2','-Wall','-Werror','-fblocks','-DXY_PANEL_RESUME',*[ '-I'+str(i) for i in (src,before,src.parent/'R42',src.parent/'R32',base/'Wake',base)],tmp/'xywake.c','-framework','IOKit','-framework','CoreFoundation','-o',d/'xywake'],check=True)
sp.run(['codesign','-fs','-',d/'xywake'],check=True);sp.run(['codesign','--verify','--strict',d/'xywake'],check=True)
