#include "actions.h"
#include "Policy.hpp"
#include <cassert>
#include <cstdio>
int main(){
 unsigned n=0;
 for(int mode=-1;mode<=16;++mode){
  if(mode<0 || mode>13 || (mode&6)==6){assert(actionChange(mode,"close","sleep")==-1);continue;}
  assert(actionChange(mode,"press","sleep")== (mode&~1));
  assert(actionChange(mode,"press","display")== (mode|1));
  assert(actionChange(mode,"open","system")== (mode|8));
  assert(actionChange(mode,"open","assist")== (mode&~8));
  assert(actionChange(mode,"close","system")== (mode&~6));
  assert(actionChange(mode,"close","sleep")== ((mode&~6)|2));
  assert(actionChange(mode,"close","display")== ((mode&~6)|4));
  assert(actionChange(mode,"open","off")==-1 && actionChange(mode,"press","sleep;exit")==-1);
  for(int old=-1;old<2;old++)for(int now=-1;now<2;now++)for(int native=-1;native<2;native++){
   auto e=lidEvent(mode,old,now,native);
   assert((e==Assist)==(old==1 && now==0 && !(mode&8)));
   assert((e==DisplayOff)==(old==0 && now==1 && !native && (mode&4)));
   assert((e==SystemSleep)==(old==0 && now==1 && !native && (mode&2)));++n;
  }
 }
 for(int f=0;f<16;f++)for(unsigned state=0;state<=5;state++){
  auto a=xyPress(f&1,f&2,state,f&4,f&8);
  assert((a==XYPress::Sleep)==(f==1 && state==4));
  assert((a==XYPress::Display)==((f&3)==1 && state<5 && (state<4 || (f&12))));++n;
 }
 printf("%u lid and button outcomes verified\n",n);
}
