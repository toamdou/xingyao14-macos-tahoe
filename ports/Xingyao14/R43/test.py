from pathlib import Path as P
import subprocess as sp,os
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R43';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
s=(d/'idle/PhxS0ix.cpp').read_text();assert 'OSArray::withCapacity(1)' not in s
enter=s[s.index('            xyKBefore=xyField'):s.index('            if (ecDev && gLps0 != 0')];leave=s[s.index('        if (ecDev && xyArmed)'):s.index('        if (ecDev && ecS0i3Entered)')]
cond=s.split('if (xy41::eligible')[1].split(') {')[0]
(tmp/'cases.cpp').write_text('''#include "input.h"
#include <cassert>
#include <cstring>
#include <cstdio>
int ms,code,requests;
int xyField(int,const char *name,int){return strcmp(name,"MSFL")?2:ms;}
bool xyDsm(int,unsigned fn){requests|=1<<fn;if(fn && !(code&2))ms=fn==7;return !(code&(fn==0?1:fn==7?4:8));}
int main(){for(unsigned i=0;i<65536;i++){
 unsigned xyBefore=((i&255)<<8)|((i>>8)<<24)|0x150000u;
 if(xy41::eligible'''+cond+'''){
 assert(!(xyBefore&xy41::status));auto armed=xy41::enable(xyBefore);
 assert((armed^xyBefore)==xy41::wake && xy41::restore(armed)==xyBefore);
 if(xyBefore==0x08150800)assert(armed==0x08152800);
 }}
 for(code=0;code<128;code++){
 ms=(code>>4)&1;requests=0;int ecDev=1,gOsHint=!(code&32),xyPep=!(code&64),gLps0=0,gEcMods=0,xyStep,xyKBefore,xyKAfter,xyEnter,xyExit,xyMaskLength,xyMask,xyDsmRc,xyRc7,xyRc8,xyIn,xyOut,xyLevelIn;bool xyArmed=false,wasDeepIdle=true;
'''+enter+leave+'''
 assert(!xyArmed);if(code&112){assert(!requests);continue;}
 if(code&1){assert(requests==1);continue;}
 assert(requests==(code&2?129:385));assert(ms==0);
 assert((xyStep==5)==!(code&14));
 }
 puts("GPIO round-trip and 128 PEP cases passed");}
''')
for file,args in [(tmp/'cases.cpp',[]),(d/'idle/test_board.cpp',[root/'R21/tmp/FACP1.aml'])]:
 sp.run(['clang++','-std=c++17','-fsanitize=address,undefined','-I'+str(d/'idle'),file,'-o',tmp/file.stem],check=True);sp.run([tmp/file.stem,*args],check=True)
