#include "ax210.h"
#include <cassert>
int main(){
 unsigned data[]={0x14ee1022,0x27258086,0x10100,2,0,1024,1024,0x60011e0f,0x6001000f,2048};
 auto ok=[&]{return xyAxReady(data[0],data[1],data[2],data[3],data[4],data[5],data[6],data[7],data[8],data[9]);};
 assert(ok());
 for(int i=0;i<10;i++){unsigned original=data[i];data[i]=i==4?1:0;assert(!ok());data[i]=original;}
 data[4]=2;assert(ok());data[1]=0x10811e49;assert(!ok());
}
