from pathlib import Path as P
import os,shutil,hashlib,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R45';tmp=out/'tmp';os.environ['TMPDIR']=str(tmp);base=root/'nahimic-linux/xingyao/halplugin';d=out/'hal'
for f in base.iterdir():
 if f.suffix in ('.mm','.cpp','.hpp','.sh'):shutil.copy(f,d)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(d/'engine.cpp')=='f47db847f9f118443525f5ebfa114310d1d4b8930034495688102e2e699ed9e8'
assert sha(d/'XingyaoAudio.mm')=='ad915b77f5f852db6c8f48f2927cf8666e55ebf4dc02562054898cca79160ea8'
assert 'AVX2' in sp.check_output(['sysctl','-n','machdep.cpu.leaf7_features'],text=True)
def bench(name,flags):
 sp.run(['clang++','-std=c++17','-O2',*flags,'-I.',src/'bench.cpp','engine.cpp','-o',tmp/name],cwd=d,check=True)
 with (tmp/(name+'.pcm')).open('wb') as f,(tmp/(name+'.log')).open('w') as log:sp.run([tmp/name,'/Users/Shared/gpu/ctl/xy-fir.bin'],stdout=f,stderr=log,check=True)
 print(name,sha(tmp/(name+'.pcm')),(tmp/(name+'.log')).read_text().splitlines()[:3])
bench('base',[]);shutil.copy(src/'fir.h',d)
p=d/'engine.cpp';s=p.read_text();i=s.index('            for (int i = 0; i < n; ++i) {\n                const float* buf');j=s.index('            std::memmove',i);s=s[:i]+'''            xyFir(work[c],firBuf_[c]+kFirTaps-1,fir_[c],n,kFirTaps);
'''+s[j:];p.write_text(s.replace('#include <cstring>','#include <cstring>\n#include "fir.h"'))
p=d/'XingyaoAudio.mm';s=p.read_text().replace('        e = AudioDeviceStart(g.aggID, g.ioProc);','''        // Only our own speaker tap opts in to idle sleep. Playback clients keep their assertions.
        AudioObjectPropertyAddress sleepKey{kAudioHardwarePropertySleepingIsAllowed,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
        UInt32 allowed=1,actual=0,size=sizeof(actual);
        auto rc=AudioObjectSetPropertyData(kAudioObjectSystemObject,&sleepKey,0,nullptr,sizeof(allowed),&allowed);
        if(!rc)rc=AudioObjectGetPropertyData(kAudioObjectSystemObject,&sleepKey,0,nullptr,&size,&actual);
        XYLog("[tap] idle sleep rc=%d allowed=%u",(int)rc,(unsigned)actual);
        e = AudioDeviceStart(g.aggID, g.ioProc);''');assert s.count('kAudioHardwarePropertySleepingIsAllowed')==1;p.write_text(s)
for n,flags in [('vector',[]),('san',['-fsanitize=address,undefined'])]:
 bench(n,flags);assert sha(tmp/(n+'.pcm'))==sha(tmp/'base.pcm')
with (tmp/'build.log').open('w') as f:sp.run(['zsh','build.sh'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
k=d/'build/XingyaoAudio.driver';sp.run(['codesign','--verify','--strict',k],check=True);print(sha(k/'Contents/MacOS/XingyaoAudio'))
