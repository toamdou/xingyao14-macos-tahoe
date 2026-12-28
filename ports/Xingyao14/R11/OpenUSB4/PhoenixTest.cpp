#include "Phoenix.hpp"
#include "PhoenixProtocol.hpp"
#include <cassert>
#include <map>
struct Mock {
    std::map<unsigned,uint32_t> regs;
    unsigned calls=0,fail=0;
    bool allocated=false,stall=false;
    void delay() {}
    uint32_t &at(phoenix::Reg r) {
        return regs[(unsigned(r.route)<<24)|(unsigned(r.port)<<18)|(unsigned(r.space)<<16)|r.off];
    }
    bool operator()(bool write,phoenix::Reg r,uint32_t *v) {
        if (++calls==fail) return false;
        for(unsigned i=0;i<r.count;i++,r.off++) {
            if (!write) {v[i]=at(r);continue;}
            at(r)=v[i];
            if (r.space==kUSB4SpaceSwitch && r.off==26) {
                at(r)&=0xffff;
                if (at(r)==17) allocated=true;
                if (at(r)==18) allocated=false;
            }
            if (r.space==kUSB4SpacePort && r.off==38) at(r)&=~(1u<<25);
            if (!r.route && r.port==6 && r.off==34 && !stall) at({0,6,33})=v[i]&(1u<<31);
        }
        return true;
    }
    Mock() {
        for (auto r:{phoenix::Reg{0,6,5},phoenix::Reg{0,1,5},phoenix::Reg{1,7,5},phoenix::Reg{1,2,5}})
            at(r)=15|(15<<11);
        at({0,1,4})=at({1,2,4})=64<<20;
        at({1,7,34})=64;
        at({0,6,36})=at({1,7,36})=0x2300;
        at({0,6,39})=1u<<31;
    }
};
static void protocols(bool dp) {
    auto start=[&](phoenix::Protocol &p,Mock &m){return p.start(m,{6,32},{7,32},1,2,48,dp,true);};
    Mock good;phoenix::Protocol path={};
    assert(start(path,good));
    const unsigned calls=good.calls;
    assert(good.at({0,6,16,kUSB4SpaceHops})>>31);
    assert((good.at({1,2,18,kUSB4SpaceHops})>>31)==unsigned(dp));
    assert(good.allocated==dp);
    assert(path.stop(good) && !good.allocated && !path.used);
    assert(!good.at({0,6,16,kUSB4SpaceHops}) && !good.at({1,2,18,kUSB4SpaceHops}));
    for(unsigned fail=1;fail<=calls;fail++) {
        Mock m;m.fail=fail;phoenix::Protocol p={};
        assert(!start(p,m));
        p.stop(m);
        assert(!(m.at({0,6,32})>>31) && !(m.at({1,7,32})>>31));
        assert(!m.at({0,6,16,kUSB4SpaceHops}) && !m.at({1,2,18,kUSB4SpaceHops}));
        assert(!m.allocated);
    }
    Mock busy;busy.at({1,2,16,kUSB4SpaceHops})=1u<<31;
    assert(!start(path,busy));path.stop(busy);
    assert(busy.at({1,2,16,kUSB4SpaceHops})==1u<<31);
    Mock timeout;timeout.stall=true;timeout.at({0,6,39})=0;
    assert(!start(path,timeout));path.stop(timeout);
}
static void dock() {
    using namespace phoenix;
    assert(primaryLane(true,2,0xc0) && !primaryLane(true,3,0));
    assert(primaryLane(false,3,0) && !primaryLane(false,2,0));
    assert(available(64<<20|12,33)==17 && !available(46<<20|12,33));
    for (unsigned fault=0,limit=0;fault<=limit;fault++) {
        Mock m; Protocol usb={},dp={}; Path pci={};
        m.at({0,6,5})=8|(8<<11);m.at({1,7,5})=8|(8<<11);
        m.at({0,8,5})=9|(8<<11);m.at({1,9,5})=8|(9<<11);
        m.at({0,8,36})=m.at({1,9,36})=0x2300;
        m.at({0,8,39})=1u<<31;m.at({1,9,34})=64;
        assert(usb.start(m,{6,32},{7,32},1,2,48,false,true,9));
        unsigned base=m.calls;
        if(fault) m.fail=base+fault;
        assert(dp.start(m,{8,32},{9,32},1,2,48,true,true,10,32,true)==!fault);
        if(!fault) {
            limit=m.calls-base;
            auto io=[&](bool w,const Path::Entry &e,unsigned i,uint32_t *v){
                return m(w,{uint8_t(e.route),uint8_t(e.port),uint16_t(e.offset),
                       uint8_t(i<4?kUSB4SpaceHops:kUSB4SpacePort),uint8_t(i<4?2:1)},v);
            };
            assert(pci.activate(io,1,5,32,48,2,3,32,29,17,true));
            for(unsigned id=8;id<=11;id++) assert(m.at({1,2,uint16_t(id*2),kUSB4SpaceHops})>>31);
            assert((m.at({0,8,18,kUSB4SpaceHops})&2047)==11);
            assert(pci.restore(io));
        }
        assert(dp.stop(m) && !m.allocated);
        assert(m.at({0,1,18,kUSB4SpaceHops})>>31);
        assert(m.at({0,1,48+USB4_PORT_CS_19})&USB4_PORT_CS_19_PC);
        assert(usb.stop(m));
        assert(!m.at({0,1,48+USB4_PORT_CS_19}));
        for(unsigned id=8;id<=11;id++) assert(!m.at({1,2,uint16_t(id*2),kUSB4SpaceHops}));
    }
}
int main() {
    dock();
    protocols(false);protocols(true);
    using namespace phoenix;
    assert(selectMode(5,2,0,0,0,0)==Mode::usb && selectMode(6,3,0,0,0,0)==Mode::display);
    assert(selectMode(5,4,0,0,0,0)==Mode::network && selectMode(5,5,0,0,0,0)==Mode::automatic && selectMode(6,6,0,0,0,0)==Mode::invalid);
    assert(selectMode(6,-1,1,0,1,0)==Mode::invalid && selectMode(6,-1,0,0,0,1)==Mode::network);
    assert(irqMask(false)==8 && irqMask(true)==26);
    assert(netRoute(1,1,false) && !netRoute(1,1,true) && !netRoute(0x101,1,false) && !netRoute(0,0,false));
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
