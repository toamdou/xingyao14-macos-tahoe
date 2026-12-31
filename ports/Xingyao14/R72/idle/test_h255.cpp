#include <cassert>
#include <cstdint>
#include "phx_clpc_policy.h"
int main() {
    // P916F H 255 debug.phx_cppc_dump. Runtime discovers CAP1 per CPU.
    const uint8_t hi[]={196,202,220,208,214,232,226,232};
    PhxClpcCpuView v[16]={};
    auto profile=phx_clpc_default_profile();
    for(int i=0;i<16;i++) {
        v[i].highest=hi[i/2]; v[i].online=v[i].idle=1;
        PhxClpcCaps caps={16,44,150,hi[i/2]};
        assert(phx_clpc_decide(&caps,&profile,false,PHX_URG_BACKGROUND,0,0).max_perf==150);
    }
    assert(phx_clpc_choose_cpu(0,15,-1,12,v,16).cpu==10);
    v[10].idle=0;
    assert(phx_clpc_choose_cpu(0,15,-1,12,v,16).cpu==14);
    v[14].idle=0;
    assert(phx_clpc_choose_cpu(0,15,-1,12,v,16).cpu==12);
}
