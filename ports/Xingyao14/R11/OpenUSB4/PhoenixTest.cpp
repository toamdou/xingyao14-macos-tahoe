#include "Phoenix.hpp"
#include <cassert>
int main() {
    using namespace phoenix;
    assert(!memoryWindow(0x0000fff0) && !memoryWindow(0x0001fff1,~0u,0));
    assert(memoryWindow(0xb080b060) && memoryWindow(0x10011001,1,1));
    assert(ringsIdle(0x40000000,0x40000000));
    for (int failure=-1; failure<21; ++failure) {
        Path p={};
        uint32_t regs[7][2]={};
        int step=0;
        auto io=[&](bool write,const Path::Entry &e,unsigned i,uint32_t *words){
            assert(i<7 && e.port && e.offset);
            for (unsigned k=0;k<(i<4?2u:1u);k++) {
                if (write) regs[i][k]=words[k]; else words[k]=regs[i][k];
            }
            return step++!=failure;
        };
        assert(p.activate(io,1,8,32,56,1,9,32,12,16)==(failure<0));
        if (failure<0) {
            assert(p.written==7 && (regs[6][0]&USB4_PORT_CS_19_PC));
            assert(p.entries[0].route==1 && p.entries[2].route==0);
            for(unsigned i=0;i<6;i++) assert(regs[i][0]>>31);
        }
        assert(p.restore(io));
        for(auto &r:regs) assert(!r[0] && !r[1]);
        regs[4][0]=1u<<31;
        assert(!p.activate(io,1,8,32,56,1,9,32,12,16) && !p.written);
    }
    for (unsigned i=0;i<2;i++) {
        unsigned id=0x16681022+(i<<16);
        assert(bridge(5+i,0,3+i,1,0x14ef1022,0x060400));
        assert(!bridge(5+i,0,4-i,1,0x14ef1022,0x060400));
        assert(!bridge(5+i,1,3+i,1,0x14ef1022,0x060400));
        assert(match(id,0xe0051d05,0xc0340,0,5+i));
        assert(!match(id,0xe0051d05,0xc0340,0,6-i));
        assert(!match(id,0xe0051d05,0xc0330,0,5+i));
        assert(!match(id,0,0xc0340,0,5+i));
    }
    assert(!match(0x162e1022,0xe0051d05,0xc0340,0,5));
    assert(grant(0,15,4) && !grant(0,3,4) && !grant(16,15,4));
    assert(ringsIdle(0,0) && !ringsIdle(~0u,0) && !ringsIdle(0,1u<<31));
    assert(dmaMode(4)==(1u<<17));
    assert(!usb4LookupHostRouterName(0x8086,0x1668));
    assert(usb4LookupHostRouterName(0x8086,0x15d9));
    constexpr unsigned len=NHI_REG_HOP_COUNT+4;
    for (unsigned pm=1;pm<=3;pm++) assert(blocked(pm,2,len));
    assert(blocked(0xffff,2,len) && blocked(0,0,len) && blocked(0,2,len-1));
    assert(!blocked(0,2,len) && blocked(0,0xffff,len));
    assert(!valid(0) && !valid(~0u) && !valid(0xff0001));
    assert(valid(0x400010) && hops(0x400010)==16 && version(0x400010)==64);
}
