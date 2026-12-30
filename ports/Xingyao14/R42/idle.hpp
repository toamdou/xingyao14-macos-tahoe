#pragma once
namespace xy42 {
inline bool empty(unsigned lane, unsigned links, unsigned bridgeId, unsigned linkStatus, bool children) {
    return lane==7 && links==0 && bridgeId==0x14ef1022u && linkStatus!=0xffff && !(linkStatus&0x2000u) && !children;
}
}
