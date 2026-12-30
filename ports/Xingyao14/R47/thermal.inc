// P916F EC0.THMM owns ALIB 0x0c and the three DPTC limits.
// 0 releases override to the current Fn+X profile. Never change EC fan mode.
static int xyRequested=-1,xyApplied=-1,xyDptc=-1;
int PhxS0ix::thermal(int){return ENOTSUP;}
namespace {
static int xyThermal(struct sysctl_oid *oid,void *,int,struct sysctl_req *req){
    int v=xyRequested; int rc=sysctl_handle_int(oid,&v,0,req);
    if(rc || !req->newptr) return rc;
    if(v<0 || v>2 || !gSelf) return EINVAL;
    return gSelf->thermal(v);
}
}
