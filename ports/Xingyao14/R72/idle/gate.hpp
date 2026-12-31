#pragma once
namespace xy59 {
inline int legacy(unsigned long long value){return value>2147483647ull?2147483647:static_cast<int>(value);}
inline unsigned missing(const unsigned *states){
 unsigned mask=0;
 for(unsigned i=0;i<6;++i)if(states[i]>=0xffffu || (states[i]&3u)!=3u)mask|=1u<<i;
 return mask;
}
inline bool admit(unsigned missingDevices,bool router0,bool router1,bool gpu,bool fch){
 return missingDevices==0 && router0 && router1 && gpu && fch;
}
}
