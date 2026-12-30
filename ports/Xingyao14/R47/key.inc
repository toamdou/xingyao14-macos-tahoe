// HPT DSDT EC0.ERAM ByteAcc KBBL. Never access KBST or the Wujie EC map.
static int xySaved=-1;
int PhxS0ix::keyLight(int off){
    if(!ecDev || inDeepIdle || gQuiesced || !gSt.ecReady) return EBUSY;
    if((off && xySaved>=0) || (!off && xySaved<0)) return 0;
    int level=xyField(ecDev,"KBBL",2);
    if(level<0) return EIO;
    if(!off && level!=0){xySaved=-1;return 0;}
    if(off && level==0)return 0;
    auto md=IOMemoryDescriptor::withPhysicalAddress(0xfeec2333ULL,1,kIODirectionInOut);
    if(!md)return ENOMEM;
    auto map=md->map(kIOMapInhibitCache); md->release();
    if(!map)return ENOMEM;
    auto reg=reinterpret_cast<volatile UInt8 *>(map->getVirtualAddress());
    int rc=EIO;
    if(reg && *reg==level && xyField(ecDev,"KBBL",2)==level && *reg==level){
        int target=off?0:xySaved;
        if(off)xySaved=level;
        *reg=(UInt8)target; OSSynchronizeIO();
        if(*reg==target && xyField(ecDev,"KBBL",2)==target){
            if(!off)xySaved=-1;
            rc=0;
        }
    }
    map->release();return rc;
}
namespace {
static int xyLamp(struct sysctl_oid *oid,void *,int,struct sysctl_req *req){
    int v=xySaved;int rc=sysctl_handle_int(oid,&v,0,req);
    if(rc || !req->newptr)return rc;
    if(!gSelf || (v!=0 && v!=1))return EINVAL;
    return gSelf->keyLight(v);
}
}
