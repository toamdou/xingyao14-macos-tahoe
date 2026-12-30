// P916F EC0.THMM owns ALIB 0x0c and the three DPTC limits.
// 0 releases override to the current Fn+X profile. Never change EC fan mode.
static int xyRequested=-1,xyApplied=-1,xyDptc=-1;
int PhxS0ix::thermal(int mode){
    if(!ecDev || inDeepIdle || sawDeepIdleSleep || gQuiesced) return EBUSY;
    int fw=xyField(ecDev,"FTVL",3), ac=xyField(ecDev,"ACIN",1);
    xyDptc=xyField(ecDev,"\\DPTC",1);
    if(xyDptc!=1 || fw<1 || ac<0 || ac!=gClpcAc) return EAGAIN;
    int target=mode?mode:fw;
    if(fw==3) target=3;
    if(target==2 && (!ac || fw!=2)) target=1;
    OSObject *arg=OSNumber::withNumber((unsigned long long)target,32);
    if(!arg) return ENOMEM;
    IOReturn rc=ecDev->evaluateObject("THMM",nullptr,&arg,1);
    arg->release();
    if(rc!=kIOReturnSuccess) return EIO;
    xyRequested=mode;xyApplied=target;return 0;
}
namespace {
static int xyThermal(struct sysctl_oid *oid,void *,int,struct sysctl_req *req){
    int v=xyRequested; int rc=sysctl_handle_int(oid,&v,0,req);
    if(rc || !req->newptr) return rc;
    if(v<0 || v>2 || !gSelf) return EINVAL;
    return gSelf->thermal(v);
}
}
