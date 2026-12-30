#include <cstdint>
#include <cassert>
#include <cstdio>
struct IOService {template<class... A>void setProperty(A...){} } fb;
#define SYSLOG(...) ((void)0)
#define IOLockLock(x) ((void)0)
#define IOLockUnlock(x) ((void)0)
#define kMillisecondScale 0
void clock_interval_to_deadline(int,int,uint64_t*){}
IOService *activeFramebuffer=&fb,*blankingVblankOwner;
uint64_t vblankParkDeadline;
bool wantsBlank,auxBlanked,originalVblank,oledSleep=true;
unsigned requestedLevel,sliderLevel=512,sliderMax=1024;
unsigned luminanceForSlider(unsigned x){return x;}
int writes,failures,pauses,panelMap;
bool interrupt;
struct Reg {
 bool transfer(int,bool write,int addr,uint8_t *data,int){
  if(!write){assert(addr==0x202);data[0]=data[1]=0x77;data[2]=1;return true;}
  if(addr==0x32f){assert(*data==1);writes++;}return true;
 }
};
Reg registers(int){return {};}
namespace panelaux {
struct Sink {int channel,sinkCaps=0x11,mode=0,sourceControl=1;};
bool readSink(Reg,int,Sink&){return failures--<=0;}
bool activeAmdOled(Sink){return true;}
}
panelaux::Sink activeSink;
bool originalSetBrightness(IOService*,unsigned){assert(false);return false;}
bool originalReadBrightness(IOService*,unsigned*){return false;}
bool blankOledLocked(){return auxBlanked=true;}
void resumeVblankLocked(IOService*){}
void originalDisplayPower(IOService*,bool){}
void displayPower(IOService*,bool);
void IOSleep(int ms){assert(ms==25);pauses++;if(interrupt)displayPower(&fb,false);}
#include "panel-path.inc"
int main(){
 for(int n=0;n<=3;n++)for(int cancel=0;cancel<=1;cancel++){
  failures=n;interrupt=cancel;pauses=writes=0;
  displayPower(&fb,false);assert(auxBlanked);
  assert(setBrightness(&fb,600));assert(!writes);
  displayPower(&fb,true);displayPower(&fb,true);assert(!writes && auxBlanked);
  bool ok=setBrightness(&fb,600);
  assert(ok==(n<3 && !(cancel && n>0)));assert(writes==int(ok));assert(auxBlanked!=ok);assert(pauses<=2);
 }
 puts("8 native reveal, AUX failure and power reversal cases passed");
}
