#include "edge.hpp"
#include <cassert>
#include <cstdio>
int main(){
 using namespace xy57;
 assert(residency(1,2,1,2)==0 && residency(0,0,100,99)==-1);
 assert(residency(0,0,1,480000000001ull)==10000000000ll);
 assert(residency(0,0,1,~0ull)==-1 && residency(1,2,1,11)==-1);
 unsigned n=0;assert(stamp([&](unsigned i){++n;return i?(n==1?1u:2u):3u;},0)==0x200000003ull);
 assert(stamp([&](unsigned){return n++;},0)==~0ull);
 assert(pending(0x10,0x20,0x800008,0x10800)==0);
 assert(pending(0x410,0x20,0x800,0x10800)==0x800);
 assert(pending(0x410,0x420,0,0)==0x400 && pending(0x100,0x100,0,0)==0x100);
 assert(!pending(65535,65535,~0u,~0u));
 assert(!memoryReady(0,0xffff) && !memoryReady(0,4) && !memoryReady(0xffff,6));
 unsigned v,ok=0,blocked=0;
 while(scanf("%x",&v)==1){if(memoryReady(v,6))ok++;else blocked++;}
 printf("NHI D0=%u blocked=%u\n",ok,blocked);assert(ok==108 && blocked==4);
}
