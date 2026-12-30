# Reuse the validated one-byte KBBL mapping and existing sleep ownership.
a=a.replace('    int xyLevel();','    int xyLevel();\n    int adjust54(int expected,int target);')
i=a.index('    auto md=IOMemoryDescriptor::withPhysicalAddress(0xfeec2333ULL');j=a.index('        int target=off?',i)
method='''int PhxS0ix::adjust54(int level,int target){
    if(level<0||level>2||target<0||target>2)return EINVAL;
    if(xySaved>=0 || !gSt.ecReady || !ecDev || gQuiesced || sawDeepIdleSleep || inDeepIdle || xyField(ecDev,"LIDS",1)!=1)return EBUSY;
    if(xyLevel()!=level)return EAGAIN;
    if(level==target)return 0;
'''+a[i:j]+'''        if(!inDeepIdle && !sawDeepIdleSleep && !gQuiesced && xySaved<0){
            *reg=(UInt8)target;OSSynchronizeIO();
            if(*reg==target && xyLevel()==target)rc=0;
        }
    }
    map->release();return rc;
}
namespace {
static int xy54Light(struct sysctl_oid *oid,void *,int,struct sysctl_req *req){
    if(!gSelf)return ENXIO;
    int v=gSelf->xyLevel();int rc=sysctl_handle_int(oid,&v,0,req);
    if(rc||!req->newptr)return rc;
    if(v<0||v>22)return EINVAL;
    return gSelf->adjust54(v/10,v%10);
}
}
'''
a=a.replace('int PhxS0ix::keyLight(int off){',method+'int PhxS0ix::keyLight(int off){').replace('static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *);','''static int xy54Light(struct sysctl_oid *,void *,int,struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy54_light, CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_LOCKED, nullptr, 0, xy54Light, "I", "KBBL write expected*10+target");
static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *);''').replace('    &sysctl__debug_xy24_kb_boot,','    &sysctl__debug_xy54_light,\n    &sysctl__debug_xy24_kb_boot,')
