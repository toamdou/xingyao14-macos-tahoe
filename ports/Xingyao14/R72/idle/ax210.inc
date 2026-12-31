#include "ax210.h"
int PhxS0ix::xyAx(int set) {
    if(inDeepIdle || sawDeepIdleSleep || gQuiesced || gIdleSleepHold || aspmActive || gAspmL12 || pulseBusy) return -1;
    PciSlot *root=nullptr,*ep=nullptr;
    for(unsigned i=0;i<pciCount;i++) {
        auto &s=pciList[i];
        if(s.d3Bit!=0x40 || !s.l1ssCap || !s.pcieCap || !s.dev || s.dev->isInactive())continue;
        if(s.isBridge && !s.bus && s.devNum==2 && s.fn==2)root=&s;
        if(!s.isBridge && s.bus==1 && !s.devNum && !s.fn)ep=&s;
    }
    if(!root || !ep)return -1;
    auto rd=[](PciSlot *s,unsigned off){return s->dev->configRead16(IOByteCount(s->pcieCap+off));};
    auto l1=[](PciSlot *s){return s->dev->configRead32(IOByteCount(s->l1ssCap+8));};
    auto d0=[](PciSlot *s){return !(s->dev->configRead16(IOByteCount(s->pmCap+4))&3u);};
    if(!d0(root) || !d0(ep))return -1;
    auto old=rd(ep,0x10);
    if(!xyAxReady(root->dev->configRead32(0),ep->dev->configRead32(0),root->dev->configRead32(0x18),
       rd(root,0x10),old,rd(root,0x28),rd(ep,0x28),l1(root),l1(ep),ep->dev->configRead32(IOByteCount(ep->pcieCap+12))))return -1;
    if(set<0 || ((old>>1)&1)==set)return (old>>1)&1;
    if(gQuiesced || sawDeepIdleSleep || inDeepIdle || !d0(ep) || rd(ep,0x10)!=old)return -1;
    const auto off=IOByteCount(ep->pcieCap+0x10);
    ep->dev->configWrite16(off,static_cast<uint16_t>((old&~2u)|(static_cast<unsigned>(set)<<1)));
    auto now=rd(ep,0x10);
    if(now!=0xffff && (now&3)==(set<<1))return set;
    if(now!=0xffff && d0(ep))ep->dev->configWrite16(off,static_cast<uint16_t>((now&~2u)|(old&2u)));
    return -1;
}
namespace {
static int xyAxSysctl(struct sysctl_oid *oid,void *arg,int index,struct sysctl_req *req){
    if(!gSelf)return ENXIO;
    int v=gSelf->xyAx(-1);
    if(v<0)return EBUSY;
    int err=sysctl_handle_int(oid,&v,0,req);
    if(err || !req->newptr)return err;
    if(v!=0 && v!=1)return EINVAL;
    return gSelf->xyAx(v)==v ? 0 : EIO;
}
}
