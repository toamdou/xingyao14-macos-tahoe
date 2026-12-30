#include <initializer_list>
#include "idle.hpp"
#include "wake42.h"
#include <cassert>
int main(){
 for(unsigned i=0;i<16;i++)for(unsigned use=0;use<16;++use)for(unsigned status:{0u,0xffffu,0x2000u})for(bool child:{true,false}){
   assert(xy42::empty(i,use,0x14ef1022,status,child)==(i==7&&!use&&!status&&!child));
   assert(!xy42::empty(i,use,0xffffffff,status,child));
 }
 assert(!xyPin(" | wake: w0=0x00004000 wp58=0x18010900",8));
 assert(!xyPin(" | wake: w0=0x00000001 wp1=0x18010900",0));
 assert(xyPin(" | wake: w0=0x00000001 wp0=0x18153a00",0));
 assert(xyPin(" | wake: w0=0x00000004 wp8=0x28153b00",8));
 assert(!xyPin(" wp8=0x28153b00 | wake: w0=0x00000000",8));
 assert(!xyPin(" | wake: wp8=0xffffffff",8));
 puts("3072 PCI policy outcomes, 6 wake cases passed");
}
