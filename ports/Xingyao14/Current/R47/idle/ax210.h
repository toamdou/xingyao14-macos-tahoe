#pragma once
// GPP6 already advertises and enables ASPM L1.2 on this board. The endpoint
// firmware programs L1SS and LTR. Change only Link Control ASPM bit 1.
static inline bool xyAxReady(unsigned rootID,unsigned epID,unsigned buses,unsigned rootLink,unsigned epLink,
                             unsigned rootCtl,unsigned epCtl,unsigned rootL1,unsigned epL1,unsigned linkCap){
    return rootID==0x14ee1022u && epID==0x27258086u && ((buses>>8)&255u)==1 &&
      rootLink!=0xffff && (rootLink&3)==2 && epLink!=0xffff && !(epLink&1) &&
      rootCtl!=0xffff && epCtl!=0xffff && (rootCtl&epCtl&0x400) &&
      rootL1!=0xffffffff && epL1!=0xffffffff && (rootL1&epL1&4) &&
      linkCap!=0xffffffff && (linkCap&(1u<<11));
}
