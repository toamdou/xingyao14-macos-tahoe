#pragma once
#include "USB4Regs.hpp"

namespace phoenix {
enum class Mode : unsigned { host,pcie,usb,display,network,automatic,invalid };
inline bool primaryLane(bool amd,unsigned port,unsigned cap) { return amd ? cap!=0 : (port&1)!=0; }
inline unsigned available(uint32_t cs4,unsigned reserved) {
    unsigned total=(cs4>>20)&1023, used=(cs4&1023)+reserved+2;
    return cs4!=~0u && total>used ? total-used : 0;
}
inline Mode selectMode(unsigned fn,int perPort,bool pci,bool usb,bool dp,bool net) {
    if (fn!=5 && fn!=6) return Mode::invalid;
    if (perPort>=0) return perPort<=5 ? Mode(perPort):Mode::invalid;
    if (unsigned(pci)+usb+dp+net>1) return Mode::invalid;
    return pci?Mode::pcie:usb?Mode::usb:dp?Mode::display:net?Mode::network:Mode::host;
}
inline bool netRoute(uint64_t route,uint8_t lane,bool active) {
    return lane && lane<=63 && route==lane && !active;
}
inline uint32_t irqMask(bool network) {
    return (1u<<3)|(network ? (1u<<1)|(1u<<4) : 0u);
}
struct Reg {
    uint8_t route,port;
    uint16_t off;
    uint8_t space=kUSB4SpacePort,count=1;
};
struct Adapter {
    uint8_t port,cap;
    Reg at(uint8_t route,unsigned off=0,uint8_t count=1) const {
        return {route,port,uint16_t(cap+off),kUSB4SpacePort,count};
    }
};

// Single USB4 link, no intermediate switch. Each change is logged before TX
// since a timed-out write may have reached the adapter.
struct Protocol {
    struct Change {Reg reg;uint32_t old[2];uint32_t mask[2];} log[20];
    unsigned used;
    Adapter host,device;
    uint8_t lane,up,wire;
    bool dp,resource,bwSaved;
    uint32_t allocation,scale;
    static constexpr uint32_t high=1u<<31;

    template<class IO> bool change(IO &io,Reg r,uint32_t m,uint32_t v,uint32_t m2=0,uint32_t v2=0) {
        if (used>=20) return false;
        auto &c=log[used];c={r,{},{m,m2}};
        if (!io(false,r,c.old) || c.old[0]==~0u) return false;
        if (r.space==kUSB4SpaceHops && (c.old[0]&high)) return false;
        uint32_t next[]={(c.old[0]&~m)|(v&m),(c.old[1]&~m2)|(v2&m2)},back[2]={};
        ++used;
        return io(true,r,next) && io(false,r,back) && back[0]!=~0u &&
            !((back[0]^next[0])&m) && !((back[1]^next[1])&m2);
    }
    template<class IO> bool wait(IO &io,Reg r,uint32_t mask,uint32_t target,unsigned attempts) {
        for(unsigned i=0;i<attempts;i++) {
            uint32_t v=0;
            if (!io(false,r,&v) || v==~0u) return false;
            if ((v&mask)==target) return true;
            io.delay();
        }
        return false;
    }
    template<class IO> bool dpOp(IO &io,uint32_t op) {
        Reg cmd={0,0,26,kUSB4SpaceSwitch},meta={0,0,25,kUSB4SpaceSwitch};
        uint32_t p=host.port,v=high|op;
        if (!wait(io,cmd,high,0,20) || !io(true,meta,&p) || !io(true,cmd,&v)) return false;
        if (op==0x11) resource=true;
        if (!wait(io,cmd,high,0,100) || !io(false,cmd,&v)) return false;
        if (op==0x11 && (v&0xffff)==op && (v&0x7f000000u)) resource=false;
        return !(v&0x7f000000u) && (v&0xffff)==op;
    }
    template<class IO> bool bandwidth(IO &io,bool restore,bool bonded) {
        Reg req=host.at(0,2),ack=host.at(0,1),sc=host.at(0,3);
        uint32_t v=0,consumed=0,s=0;
        if (!io(false,req,&v) || (v&high) || !io(false,sc,&s) || (s&63)>15) return false;
        uint32_t request=v|high;
        bool ok=io(true,req,&request) && wait(io,ack,high,high,150) && io(false,ack,&consumed);
        if (ok) {
            uint32_t target=allocation,shift=scale;
            if (!restore) {
                allocation=v;scale=s;bwSaved=true;
                uint32_t a=0,b=0;
                ok=io(false,host.at(0,4),&a) && io(false,device.at(lane,4),&b) && a!=~0u && b!=~0u;
                bool fast=bonded && ((a>>12)&127)==1 && ((b>>12)&127)==1;
                shift=(s&~63u)|unsigned(fast);
                unsigned units=(9000u*125+511)/512;
                target=(v&0x7f000000u)|units|(units<<12);
            }
            for(unsigned i=0;i<=12;i+=12) {
                unsigned need=((consumed>>i)&4095)<<(s&63);
                if (need>(((target>>i)&4095)<<(shift&63))) ok=false;
            }
            uint32_t next=target|high,back=0;
            if (ok) ok=io(true,sc,&shift) && io(true,req,&next) && io(false,req,&back) &&
                !((back^next)&0xffffff);
        }
        uint32_t clear=v;
        if (io(false,req,&clear)) clear&=~high; else {clear=v;ok=false;}
        return io(true,req,&clear) && wait(io,ack,high,0,150) && ok;
    }
    template<class IO> bool hop(IO &io,uint8_t route,uint8_t in,uint8_t out,bool sink,bool video,unsigned credits) {
        uint8_t id=video?9:8;
        uint32_t words[2]={};
        uint8_t link=static_cast<uint8_t>(wire+unsigned(video));
        usb4BuildHopEntryEx(words,sink?id:link,out,true,true,uint8_t(credits),video?1:dp?2:3,dp?1:2,!video,!video&&!sink);
        return change(io,{route,in,uint16_t((sink?link:id)*2),kUSB4SpaceHops,2},0x80ffffff,words[0],0x0f00070f,words[1]);
    }
    template<class IO> bool start(IO &io,Adapter src,Adapter dst,uint8_t down,uint8_t upstream,
                                  uint8_t portCap,bool display,bool bonded,uint8_t link=8,unsigned reserved=0,bool shared=false) {
        if (used || resource || bwSaved || !src.port || !dst.port || !src.cap || !dst.cap ||
            !portCap || !down || !upstream || down==src.port || upstream==dst.port) return false;
        if(link<8 || link>254) return false;
        host=src;device=dst;lane=down;up=upstream;dp=display;wire=link;
        uint32_t a=0,b=0;
        if (!io(false,host.at(0),&a) || !io(false,device.at(lane),&b) || ((a|b)&(dp?0xc0000000u:high))) return false;
        Reg configured={0,lane,uint16_t(portCap+USB4_PORT_CS_19)};
        if (!io(false,configured,&a) || a==~0u || bool(a&USB4_PORT_CS_19_PC)!=shared) return false;
        for(unsigned i=0;i<4;i++) {
            Reg r={uint8_t(i<2?0:lane),i==0?host.port:i==1?lane:i==2?device.port:up,5};
            unsigned rx=(i&1)?wire+unsigned(dp):(dp && i==0?9u:8u);
            unsigned tx=(i&1)?wire+unsigned(dp):(dp && i==2?9u:8u);
            if (!io(false,r,&a) || a==~0u || (a&2047)<rx || ((a>>11)&2047)<tx) return false;
        }
        if (dp) {
            if (!io(false,device.at(lane,2),&a) || !(a&64) || !dpOp(io,0x10) || !dpOp(io,0x11)) return false;
            auto hs=device.at(lane,6);
            if (!io(false,hs,&a)) return false;
            a|=3u<<25;
            if (!io(true,hs,&a) || !wait(io,hs,1u<<25,0,300) || !io(false,host.at(0,4),&a) ||
                !io(false,device.at(lane,4),&b) || !a || !b || a==~0u || b==~0u) return false;
            // Legacy DP bandwidth mode. Limit the sink to HBR2 on a bonded Gen3 link.
            if (!bonded || ((b>>12)&7)>2 || ((b>>8)&15)>3) return false;
            b&=~((7u<<17)|(1u<<28));
            if (((b>>8)&15)>2) b=(b&~0xf00u)|0x200;
            if (!change(io,device.at(lane,5),~0u,a) || !change(io,host.at(0,5),~0u,b)) return false;
            // USB4 only allows NFC allocation on the ingress lane adapter.
            Reg r={lane,up,4};
            if (!io(false,r,&a) || (a&1023) || available(a,reserved)<13 || !change(io,r,1023,12)) return false;
            if (!hop(io,lane,up,device.port,true,true,0) || !hop(io,0,host.port,lane,false,true,0)) return false;
        } else if (!bandwidth(io,false,bonded)) return false;
        unsigned lc=dp?1:bonded?32:16, ac=dp?1:7;
        for(unsigned i=0;i<2;i++) {
            Reg r={uint8_t(i?lane:0),i?up:lane,4};
            if (!io(false,r,&a) || available(a,reserved)<lc) return false;
        }
        if (!hop(io,lane,up,device.port,true,false,lc) || !hop(io,0,host.port,lane,false,false,ac) ||
            !hop(io,0,lane,host.port,true,false,lc) || !hop(io,lane,device.port,up,false,false,ac)) return false;
        for(unsigned i=0;i<2;i++) {
            Reg r=i?device.at(lane):host.at(0);
            if (dp) {
                r.count=2;
                if (!change(io,r,0x07ff0000,9u<<16,0x3fffff,8|(8<<11))) return false;
            }
        }
        for(unsigned i=0;i<2;i++) {
            Reg r=i?device.at(lane):host.at(0);
            if (!change(io,r,0xc0000000u,0xc0000000u)) return false;
            if (!dp) log[used-1].old[0]|=1u<<30;
        }
        return (shared || change(io,configured,USB4_PORT_CS_19_PC,USB4_PORT_CS_19_PC)) &&
            (!dp || wait(io,host.at(0,7),high,high,500));
    }
    template<class IO> bool stop(IO &io) {
        bool ok=true;
        while(used) {
            auto &c=log[--used];uint32_t v[2]={};
            if (!io(false,c.reg,v) || v[0]==~0u) {ok=false;continue;}
            for(unsigned i=0;i<c.reg.count;i++) v[i]=(v[i]&~c.mask[i])|(c.old[i]&c.mask[i]);
            if (!io(true,c.reg,v)) ok=false;
        }
        if (bwSaved && !bandwidth(io,true,false)) ok=false;
        if (resource && !dpOp(io,0x12)) ok=false;
        bwSaved=resource=false;
        return ok;
    }
};
}
