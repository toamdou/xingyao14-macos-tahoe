"""Exercise the generated driver method and retry guard with a fake mailbox."""
from pathlib import Path as P
import subprocess as sp,os,re
root=P(__file__).resolve().parents[4];d=root/'R36';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
s=(d/'bringup/PhxBringup.cpp').read_text();abi=(d/'bringup/PhxNativeABI.h').read_text()
method=s[s.index('void PhxBringup::xyReadDpm()'):s.index('bool PhxBringup::pmSetup()')]
a=s.index('    if (pciDeviceId == 0x1900 && !gPm.dpmMax');guard=s[a:s.index('    phx_smu13_0_4_metrics m;',a)]
c=tmp/'mailbox.cpp';c.write_text('\n'.join(re.findall(r'^#define PHX_SMU_(?:DPMCLOCKS_\w+|TABLE_DPMCLOCKS)\s+\d+u',abi,re.M))+'''
#include <cassert>
#include <cstdint>
constexpr int kIOReturnSuccess=0;
struct PhxBringup {
 struct {int xyDpmReads,xyDpmLo,xyDpmHi,xyDpmResult,dpmMin,dpmMax;} gPm{};
 int xyDpmTicks=0,pciDeviceId=0x1900,rc=0,low=0,high=0;
 bool isSleeping=false,pmPaused=false,pmStop=false,suspended=false,draining=false;
 bool gpuReady(){return true;}
 int pmTransfer(int id,uint32_t *p,int n){assert(id==4 && n==304);p[74]=low;p[75]=high;return rc;}
 void xyReadDpm();void tick(){'''+guard+'''}
};
'''+method+'''
int main(){
 for(int k=0;k<6;k++){
 PhxBringup x;x.rc=k==0;x.low=k==1?99:800;x.high=k==2?4001:k==3?800:k==4?700:2700;
 x.xyReadDpm();assert(x.gPm.xyDpmResult==(k==0?-1:k==5?1:-2));
 x.isSleeping=true;for(int i=0;i<200;i++)x.tick();assert(x.gPm.xyDpmReads==1);
 x.isSleeping=false;for(int i=1;i<=400;i++){x.tick();assert(x.gPm.xyDpmReads==(k==5?1:1+(i>=4)+(i>=20)+(i>=120)));}
 assert(x.gPm.dpmMax==(k==5?2700:0));}
 PhxBringup y;y.xyReadDpm();y.low=400;y.high=2600;for(int i=0;i<200;i++)y.tick();assert(y.gPm.xyDpmReads==2 && y.gPm.dpmMax==2600);
 PhxBringup z;z.pciDeviceId=0x15bf;z.xyReadDpm();for(int i=0;i<200;i++)z.tick();assert(z.gPm.xyDpmReads==1);
}
''')
sp.run(['clang++','-std=c++17','-fsanitize=address,undefined',c,'-o',tmp/'mailbox'],check=True);sp.run([tmp/'mailbox'],check=True)
print('8 mailbox scenarios passed')
