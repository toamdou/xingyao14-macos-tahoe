#include <cassert>
#include <cstdio>
#include "src/button/Policy.hpp"
#include "src/Wake/policy.h"
int main(){
 int cases=0;
 for(unsigned state=0;state<=5;state++)for(int i=0;i<16;i++){
  bool armed=i&1, closed=i&2, dark=i&4, blank=i&8;
  auto a=xyPress(armed,closed,state,dark,blank);
  if(!armed||closed||state>4)assert(a==XYPress::Ignore);
  else if(state==4&&!dark&&!blank)assert(a==XYPress::Sleep);
  else assert(a==XYPress::Display);
  ++cases;
 }
 assert(xyRestoreNeeded(4,0,1,1,0,12,15,100,false));
 assert(xyRestoreNeeded(4,0,1,0,1,12,12,3000,false));
 assert(xyRestoreNeeded(4,0,1,0,0,12,12,10,true));
 assert(!xyRestoreNeeded(4,0,1,0,0,12,13,10,true));
 assert(!xyRestoreNeeded(4,0,1,0,0,12,12,10,false));
 assert(!xyRestoreNeeded(4,1,1,1,1,12,12,10,true));
 assert(!xyRestoreNeeded(4,0,0,1,1,12,12,10,true));
 assert(!xyRestoreNeeded(1,0,1,1,1,12,12,10,true));
 assert(!xyRestoreNeeded(4,0,1,1,1,12,12,3001,true));
 assert(!xyRestoreNeeded(4,0,1,1,1,12,12,-1,true));
 assert(!xyRestoreNeeded(4,0,1,1,1,-1,12,10,true));
 assert(!xyRestoreNeeded(4,0,1,-1,1,12,12,10,true));
 printf("PASS %d button cases + 12 display guards\n",cases);
}
