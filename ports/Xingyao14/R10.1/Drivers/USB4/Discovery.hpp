#pragma once
// Transport-independent USB4 configuration channel. No DMA or register writes.
// The caller must first verify the RX descriptor reports a config read response.
// Protocol references: Linux v6.14 drivers/thunderbolt/{ctl.c,tb_msgs.h,tb_regs.h}.
namespace xyusb4 {
using Byte=unsigned char;
using Route=unsigned long long;
static_assert(sizeof(unsigned)==4,"32-bit words");
inline unsigned checksum(const Byte *p,unsigned n) {
    unsigned c=~0u;
    while(n--){c^=*p++;for(int i=0;i<8;i++)c=(c>>1)^((0u-(c&1u))&0x82f63b78u);}
    return ~c;
}
inline unsigned be(const Byte *p){
    return unsigned(p[0])<<24 | unsigned(p[1])<<16 | unsigned(p[2])<<8 | p[3];
}
inline void put(Byte *p,unsigned v){for(int j=3;j>=0;--j){p[j]=Byte(v);v>>=8;}}
enum class Step { Offline, Router, Port, Complete, Failed };
struct Adapter {unsigned type,inMax,outMax;};
struct Discovery {
    Route route=0;
    unsigned generation=0,seq=0,port=0,maxPort=0,depth=0,tries=0;
    Step step=Step::Offline;
    Adapter ports[64]{};
    void unplug(){++generation;step=Step::Offline;port=maxPort=depth=tries=0;for(auto &a:ports)a={};}
    bool begin(Route r){
        unplug();
        for(Route v=r;v;v>>=8){
            if((v&255)==0 || (v&255)>63 || ++depth>6)return false;
        }
        route=r;seq=generation&3;step=Step::Router;return true;
    }
    bool active() const{return step==Step::Router || step==Step::Port;}
    unsigned count() const{return step==Step::Router?2:6;}
    unsigned address()const{return count()<<13|port<<19|(step==Step::Router?2u:1u)<<25|seq<<27;}
    bool request(Byte (&out)[16]) const {
        if(!active())return false;
        put(out,unsigned(route>>32));put(out+4,unsigned(route));
        put(out+8,address());put(out+12,checksum(out,12));return true;
    }
    bool timeout(unsigned epoch){
        if(!active() || epoch!=generation)return false;
        if(++tries==3){step=Step::Failed;return false;}
        seq=(seq+1)&3;return true;
    }
    bool receive(unsigned epoch,const Byte *p,unsigned bytes){
        if(!active() || epoch!=generation || !p || bytes!=16+count()*4)return false;
        if(be(p+bytes-4)!=checksum(p,bytes-4) || be(p)!=(0x80000000u|unsigned(route>>32)) ||
           be(p+4)!=unsigned(route) || ((be(p+8)^address())&~(63u<<19)))return false;
        unsigned id=be(p+12);
        if(!id || id==~0u)return false;
        if(step==Step::Router){
            unsigned v=be(p+16),last=(v>>14)&63;
            if(!last || ((v>>20)&7)!=depth || ((v>>8)&63)>last)return false;
            maxPort=last;step=Step::Port;port=1;
        }else{
            if(((be(p+24)>>20)&63)!=port)return false;
            unsigned hops=be(p+32);
            ports[port]={be(p+20)&0xffffff,hops&2047,(hops>>11)&2047};
            if(port==maxPort)step=Step::Complete;else ++port;
        }
        tries=0;seq=(seq+1)&3;return true;
    }
};
// Directly adjacent routers only. Does not authorize or activate the path.
inline bool pairable(const Discovery &host,unsigned lane,unsigned adapter,
                     const Discovery &remote,unsigned endpoint){
    if(host.step!=Step::Complete || remote.step!=Step::Complete || host.route ||
       !lane || lane>host.maxPort || host.ports[lane].type!=1 || remote.route!=lane ||
       !adapter || adapter>host.maxPort || !endpoint || endpoint>remote.maxPort)return false;
    auto a=host.ports[adapter],b=remote.ports[endpoint];
    if(a.inMax<8 || b.outMax<8)return false;
    return (a.type==0x200101 && b.type==0x200102) ||
           (a.type==0x100101 && b.type==0x100102) ||
           (a.type==0x0e0101 && b.type==0x0e0102);
}
}
