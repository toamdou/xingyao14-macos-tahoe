#pragma once
namespace xy51 {
template<class Read,class Write,class Wait>
int suspendRouter(Read read,Write write,Wait wait){
    unsigned before=0,state=0;
    if(!read(5,before)||!read(6,state)||before==~0u||state==~0u||!(state&(1u<<24)))return -1;
    if((before&1) || (state&1))return (before&state&1)?1:-2;
    if(!write((before&~15u)|1u))return -3;
    for(int i=0;i<100;i++){
        if(!read(6,state)||state==~0u)break;
        if(state&1)return i+1;
        wait();
    }
    write(before);
    return -4;
}
}
