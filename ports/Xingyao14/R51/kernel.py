from pathlib import Path as P
import os,shutil,subprocess as sp
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R51';os.environ['TMPDIR']=str(d/'tmp')
for n,v in [('usb','R42'),('idle','R47')]:shutil.copytree(r/v/n,d/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
def run(*a,**kwargs):sp.run(a,check=True,**kwargs)
run(r/'R21/tmp/acpica/20260408/bin/iasl','-p',d/'SSDT-XY51',s/'SSDT-XY51.dsl')
p=d/'idle/PhxS0ix.cpp';a=p.read_text();i=a.index('    const UInt8 uuid[]',a.index('static bool xyDsm'));j=a.index('    bool ok=rc',i)
a=a[:i]+'''    if(!ec || (fn!=0 && fn!=7 && fn!=8))return false;
    OSObject *out=nullptr;
    const IOReturn rc=ec->evaluateObject(fn==0?"X5C0":fn==7?"X5E7":"X5E8",&out);
'''+a[j:];a=a.replace('    for (auto &arg:args) { OSSafeReleaseNULL(arg); }','')
a=a.replace('static int gNoRtcWake','static bool xyLidClosed=false;\nstatic int gNoRtcWake').replace('gNoRtcWake == 2 && gEcRamReg != nullptr && (gEcRamReg[0x7Fu] & 1u) == 0','gNoRtcWake == 2 && xyLidClosed').replace('            xyKBefore=xyField','            xyLidClosed=xyField(ecDev,"LIDS",1)==0;\n            xyKBefore=xyField')
a=a.replace('        const uint32_t curGpe = pioInl(kPortGpe0En);','''        if(blockRtc && (savedHaltPm1 & kPm1RtcBit)){
            const auto en=pioInw(kPortPm1En);
            if(en!=0xffffu)pioOutw(kPortPm1En,en|kPm1RtcBit);
        }
        const uint32_t curGpe = pioInl(kPortGpe0En);''',1)
a=a.replace('xyKBoot=xyField(dev,"KBBL",2);','xyKBoot=xyField(dev,"KBBL",2);\n            setProperty("XY51PEP",xyDsm(dev,0));')
p.write_text(a);p=d/'idle/Info.plist';p.write_text(p.read_text().replace('22.11.0','22.12.0'))
run('sh',d/'idle/build.sh',r/'MacKernelSDK');run('codesign','-fs','-',d/'idle/build/PhxS0ix.kext')
p=d/'usb/OpenUSB4.cpp';a=p.read_text();shutil.copy(s/'router.hpp',p.parent)
a=a.replace('            fXY42Idle=false;\n            phoenixRelease();','''            fXY42Idle=false;
            int status=0;
            if(empty && fRingsStarted && fBar0Base && !fNetRingStarted){
                // Stop asynchronous work before using the existing Ring 0 synchronously.
                teardownInterrupts();
                status=xy51::suspendRouter(
                    [this](unsigned off,unsigned &v){return cfgRead(0,kUSB4SpaceSwitch,0,off,1,&v,20);},
                    [this](unsigned v){return cfgWrite(0,kUSB4SpaceSwitch,0,5,1,&v,30);},
                    [](){IOSleep(1);});
            }
            setProperty("XY51SLPR",status>0);
            setProperty("XY51RouterResult",static_cast<uint32_t>(status),32);
            phoenixRelease();''');assert 'XY51SLPR' in a
p.write_text('#include "router.hpp"\n'+a);run('make','-B','-j4','amd-lab',cwd=p.parent)
for k in (d/'idle/build/PhxS0ix.kext',d/'usb/build/PhoenixLab/OpenUSB4.kext'):
 run('codesign','--verify','--strict',k);run('dwarfdump','--uuid',next((k/'Contents/MacOS').iterdir()))
