#include "../Drivers/USB4/NHI.hpp"
#include "../Drivers/Audio/XYVoice.hpp"
#define CHECK(x) if(!(x))return __LINE__
int main(){
 using namespace xyusb4;
 CHECK(controller(0x16681022,subsystem,pciClass)==0);
 CHECK(controller(0x16691022,subsystem,pciClass)==1);
 CHECK(controller(0x16691022,0,pciClass)==-1);
 CHECK(controller(0x16691022,subsystem,0)==-1);
 CHECK(beforeMap(2,255,999999)==NoPM);
 CHECK(beforeMap(2,3,999999)==PoweredDown);
 CHECK(beforeMap(0,0,999999)==NoMemory);
 CHECK(beforeMap(2,0,capsOffset+3)==ShortBAR);
 CHECK(beforeMap(2,0,capsOffset+4)==ReadyToMap);
 CHECK(decode(~0u)==InvalidCaps && decode(0)==InvalidCaps);
 CHECK(decode(0x40010)==CapsReady && hops(0x40010)==16 && version(0x40010)==4);
 XYVoice f{}; float samples[4096]={};
 for(unsigned r=44100;r<=48000;r+=3900){
 for(int i=0;i<4096;i+=2){samples[i]=1;samples[i+1]=0;}
 f.process(samples,2048,r);
 CHECK(samples[0]>.4f && samples[4094]<.0001f && samples[4094]>-.0001f);
 for(int i=0;i<4096;i++) CHECK(i%2 ? samples[i]==0 : samples[i]>=-.88f && samples[i]<=.88f);
 f.reset();samples[0]=__builtin_nanf("");samples[1]=-8;
 f.process(samples,1,r);CHECK(samples[0]==0 && samples[1]==-.88f);
 samples[0]=1;f.process(samples,1,96000);CHECK(samples[0]==1 && f.rate==0);
 }
 return 0;
}

