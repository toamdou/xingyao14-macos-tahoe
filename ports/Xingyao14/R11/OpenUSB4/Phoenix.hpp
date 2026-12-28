#pragma once
#include "USB4Regs.hpp"
namespace phoenix {
inline bool memoryWindow(uint32_t reg,uint32_t baseHi=0,uint32_t limitHi=0) {
    if (reg==~0u) return false;
    auto base=(uint64_t(baseHi)<<32) | (uint64_t(reg & 0xfff0)<<16);
    auto limit=(uint64_t(limitHi)<<32) | (reg&0xfff00000u) | 0xfffffu;
    return base<=limit;
}
// One physical receptacle per P916F NHI. Program sinks before sources.
struct Path {
    struct Entry {
        unsigned route, port, offset, output, credits;
        uint32_t saved[2];
    } entries[7];
    unsigned written;
    template<class IO> bool restore(IO io) {
        bool ok=true;
        while (written) {
            unsigned i=--written;
            auto &e=entries[i];
            if (!io(true,e,i,e.saved)) ok=false;
        }
        return ok;
    }
    template<class IO> bool activate(IO io,unsigned lane,unsigned host,unsigned hc,unsigned uc,
                                     unsigned up,unsigned device,unsigned dc,unsigned hcr,unsigned dcr,bool shared=false) {
        if (written || !lane || !host || !hc || !uc || !up || !device || !dc ||
            lane==host || up==device || !hcr || !dcr || hcr>127 || dcr>127) return false;
        constexpr unsigned off=2*USB4_PCI_HOPID;
        entries[0]={lane,up,off,device,dcr,{}};
        entries[1]={0,host,off,lane,0,{}};
        entries[2]={0,lane,off,host,hcr,{}};
        entries[3]={lane,device,off,up,0,{}};
        entries[4]={lane,device,dc,0,0,{}};
        entries[5]={0,host,hc,0,0,{}};
        entries[6]={0,lane,uc+USB4_PORT_CS_19,0,0,{}};
        for (unsigned i=0;i<7;i++) {
            auto &e=entries[i];
            if (!io(false,e,i,e.saved) || e.saved[0]==~0u ||
                (i==6 ? bool(e.saved[0]&USB4_PORT_CS_19_PC)!=shared : bool(e.saved[0]>>31))) return false;
        }
        for (unsigned i=0;i<(shared?6u:7u);i++) {
            auto &e=entries[i];
            uint32_t v[]={e.saved[0],e.saved[1]}, check[2]={};
            if (i<4) usb4BuildHopEntry(v,USB4_PCI_HOPID,uint8_t(e.output),true,e.credits!=0,uint8_t(e.credits),true,!e.credits);
            else v[0]|=i==6 ? USB4_PORT_CS_19_PC : USB4_ADP_PCIE_CS_0_PE;
            // A lost response can still mean the write reached the router.
            written=i+1;
            unsigned mask=i<4 ? 0x8001ffffu : i==6 ? USB4_PORT_CS_19_PC : USB4_ADP_PCIE_CS_0_PE;
            if (!io(true,e,i,v) || !io(false,e,i,check) || check[0]==~0u || ((check[0]^v[0])&mask)) return false;
        }
        return true;
    }
};
// P916F SSDT24._DSD: both bridges have the same DID, so match by location.
inline unsigned rootDevice(unsigned fn) { return fn==5 ? 3 : fn==6 ? 4 : 0; }
inline bool bridge(unsigned fn,unsigned bus,unsigned dev,unsigned func,uint32_t id,unsigned cls) {
    return rootDevice(fn) && !bus && dev==rootDevice(fn) && func==1 && id==0x14ef1022 && cls==0x060400;
}
inline bool grant(unsigned status,unsigned value,unsigned required) {
    return !(status & ~1U) && (value & required)==required;
}
inline bool ringsIdle(unsigned tx,unsigned rx) { return !((tx | rx) & NHI_RING_FLAG_ENABLE); }
inline unsigned dmaMode(unsigned misc) { return (misc & ~(1u<<2)) | (1u<<17); }
constexpr unsigned clearStatus=0x37808, clearMask=0x38208;
inline const USB4PlatformEntry *match(uint32_t id, uint32_t sub, uint32_t cls, unsigned dev, unsigned fn) {
    auto p = usb4FindPlatformByNhi(id & 0xffff, id >> 16);
    if (!p || !(p->flags & kUSB4PlatPhoenix) || sub != 0xe0051d05 || cls != 0x0c0340 || dev != 0 ||
        fn != (p->nhiDid == 0x1668 ? 5u : 6u)) return nullptr;
    return p;
}
inline const char *blocked(unsigned pm, unsigned cmd, uint64_t length) {
    if (pm >= 0xffff) return "pm-unavailable";
    if (pm & 3) return "not-D0";
    if (cmd == 0xffff || !(cmd & 2)) return "memory-disabled";
    if (length < NHI_REG_HOP_COUNT + 4) return "short-BAR0";
    return nullptr;
}
// Linux v6.14 nhi_probe uses bits 9:0. Preserve the raw value for comparison.
inline unsigned hops(uint32_t cap) { return cap & 0x3ff; }
inline unsigned version(uint32_t cap) { return (cap >> 16) & 255; }
inline bool valid(uint32_t cap) { return hops(cap) && version(cap) != 255; }
}
