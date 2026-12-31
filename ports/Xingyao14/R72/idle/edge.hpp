#pragma once
namespace xy57 {
// The SSC latches the last entry/exit pair, including across shallow cycles.
inline long long residency(unsigned long long in0,unsigned long long out0,unsigned long long in1,unsigned long long out1){
    if(in0==~0ull||out0==~0ull||in1==~0ull||out1==~0ull)return -1;
    if(in0==in1 && out0==out1)return 0;
    if(in0==in1 || out0==out1 || !in1 || out1<=in1)return -1;
    return (out1-in1)/48ull;
}
template<class Read> unsigned long long stamp(Read read,unsigned lo){
    for(int i=0;i<3;i++){
        unsigned hi=read(lo+1),low=read(lo);
        if(hi==read(lo+1))return (static_cast<unsigned long long>(hi)<<32)|low;
    }
    return ~0ull;
}
}
namespace xy57 {
inline unsigned pending(unsigned pm,unsigned pe,unsigned gp,unsigned ge){
    // EC0 GPE 11 and enabled PM1 power/RTC only. Ignore BM_STS and unarmed sources.
    unsigned p=(pm==0xffff || pe==0xffff)?0:(pm&pe&0x500u);
    unsigned g=(gp==~0u || ge==~0u)?0:(gp&ge&0x800u);
    return p|g;
}
inline bool memoryReady(unsigned pm,unsigned cmd){return !(pm&3u) && cmd!=0xffffu && (cmd&2u);}
}
