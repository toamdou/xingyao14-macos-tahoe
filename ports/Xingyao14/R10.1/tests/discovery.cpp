#include "../Drivers/USB4/Discovery.hpp"
using namespace xyusb4;
#define REQUIRE(x) if(!(x))return __LINE__
bool feed(Discovery &d,unsigned type){
 Byte req[16]{},rx[40]{};
 if(!d.request(req))return false;
 for(int i=0;i<12;i++)rx[i]=req[i];
 rx[0]|=128;
 unsigned len=16+4*d.count();
 put(rx+12,0x16681022); put(rx+16,(2<<14)|(d.depth<<20));
 put(rx+20,type);put(rx+24,d.port<<20);put(rx+32,16|16<<11);
 put(rx+len-4,checksum(rx,len-4));
 for(unsigned i=0;i<len;i++)if(d.receive(d.generation,rx,i))return false;
 for(unsigned i=0;i<len*8;i++){
  rx[i/8]^=1<<(i%8);
  if(d.receive(d.generation,rx,len))return false;
  rx[i/8]^=1<<(i%8);
 }
 if(d.receive(d.generation-1,rx,len))return false;
 return d.receive(d.generation,rx,len);
}
int main(){
 REQUIRE(checksum((const Byte*)"123456789",9)==0xe3069283u);
 Discovery h{},r{};
 REQUIRE(!h.begin(0x100) && !h.begin(64));
 for(unsigned t=0;t<3;t++){
 unsigned type=t==0?0x200101:t==1?0x100101:0xe0101;
 REQUIRE(h.begin(0) && feed(h,0) && feed(h,1) && feed(h,type));
 REQUIRE(r.begin(1) && feed(r,0) && feed(r,1) && feed(r,type+1));
 REQUIRE(pairable(h,1,2,r,2) && !pairable(h,2,2,r,2));
 r.unplug();REQUIRE(!pairable(h,1,2,r,2));
 }
 REQUIRE(r.begin(1));auto e=r.generation;
 REQUIRE(r.timeout(e) && r.timeout(e) && !r.timeout(e) && r.step==Step::Failed);
 return 0;
}
