#pragma once
namespace xy66 {
// Caller holds gpuLock with submissions blocked. Validate the complete batch
// before committing any reclaim. queueFence handles VCN's 32-bit epoch.
template<class Q,class Fence>
bool drain(Q *q,unsigned long long target,Fence fence,unsigned &mask){
    mask=0;
    for(unsigned i=0;i<3;i++){
        auto &r=q[i];
        if(!r.ready){if(i!=2)return false;continue;}
        const unsigned h=r.head,t=r.tail,n=t-h;
        if(!n)continue;
        if(n>63 || !r.ringDw || r.killedAll)return false;
        const auto a=fence(r),b=fence(r);
        if(a!=b || !a || a>target || a==~0ull)return false;
        unsigned long long seq=0,end=r.doneEnd;
        for(unsigned j=0;j<n;j++){
            unsigned k=(h+j)&63u;
            if(r.fseq[k]<=seq || r.fseq[k]>a || r.fend[k]<=end || r.fend[k]>r.wptr || r.fseq[k]==r.killedSeq)return false;
            seq=r.fseq[k];end=r.fend[k];
        }
        if(end!=r.wptr || r.head!=h || r.tail!=t)return false;
        mask|=1u<<i;
    }
    for(unsigned i=0;i<3;i++)if(mask&(1u<<i)){
        auto &r=q[i];r.doneEnd=r.fend[(r.tail-1u)&63u];r.head=r.tail;
    }
    return true;
}
inline bool renew(bool owned,bool enter,bool exit,bool closed,bool input,unsigned rapid){
    return owned && enter && exit && closed && !input && rapid<2;
}
}
