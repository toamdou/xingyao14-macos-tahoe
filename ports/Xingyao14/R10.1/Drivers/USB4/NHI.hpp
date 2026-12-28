#pragma once
namespace xyusb4 {
constexpr unsigned capsOffset=0x39640;
constexpr unsigned subsystem=0xe0051d05;
constexpr unsigned pciClass=0x0c0340;
enum State : unsigned { WrongDevice, Suspended, NoPM, PoweredDown, NoMemory, ShortBAR, MappingFailed, InvalidCaps, CapsReady, ReadyToMap };
inline int controller(unsigned id,unsigned ss,unsigned cls) {
    if (ss!=subsystem || cls!=pciClass) return -1;
    return id==0x16681022 ? 0 : id==0x16691022 ? 1 : -1;
}
inline State beforeMap(unsigned cmd,unsigned pm,unsigned long long length) {
    if (pm==255) return NoPM;
    if (pm!=0) return PoweredDown;
    if (cmd==0xffff || !(cmd&2)) return NoMemory;
    if (length<capsOffset+4) return ShortBAR;
    return ReadyToMap;
}
inline unsigned hops(unsigned cap) { return cap&0x3ff; }
inline unsigned version(unsigned cap){return (cap>>16)&0xff;}
inline State decode(unsigned cap){
    return cap==~0u || !hops(cap) || version(cap)==0xff ? InvalidCaps : CapsReady;
}
}

