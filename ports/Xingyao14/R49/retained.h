// Only run after a real system wake. Never request user activity here.
static void retained(unsigned token,int start,int delay){
    if(token!=generation || !safeRuntime() || gpuSleeping() || lid()!=0 ||
       numberFor("IODisplayWrangler",CFSTR("IOPowerManagement"),CFSTR("CurrentPowerState"))!=4 ||
       flag("PhxAMDFB",CFSTR("XY48Panel"))!=1 || get("debug.phx_pm_state")!=1 ||
       get("debug.phx_pm_dcn_s0i3")!=3 || get("debug.phxfb_zerocopy")!=0 ||
       get("debug.phxfb_bl_dark")!=0 || get("debug.phx_hang_kills")!=0 ||
       get("debug.nvaccel_iop_fail")!=0 || !access("/Users/Shared/gpu/xywake-off",F_OK))return;
    int end=get("debug.nvaccel_iop_ok"),rc=-1;
    char state[256]={0};size_t n=sizeof(state)-1;
    if(sysctlbyname("debug.xingyao_oled",state,&n,NULL,0))return;
    if(start>=0 && end>start && strstr(state," blanked=1") && strncmp(state,"slider=0 ",9) &&
       token==generation && lid()==0 && !gpuSleeping() && get("debug.phxfb_bl_dark")==0){
        int reveal=2;
        rc=sysctlbyname("debug.xy48_training",NULL,NULL,&reveal,sizeof(reveal))?errno:0;
    }
    int fd=open("/var/root/Xingyao-R49/display.log",O_WRONLY|O_APPEND|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd>=0){
        if(lseek(fd,0,SEEK_END)>262144) (void)ftruncate(fd,0);
        dprintf(fd,"%lld +%d cycle=%d frames=%d->%d lanes=%llx retry=%d %s\n",(long long)time(NULL),delay,get("debug.phxs0ix_sleeps"),start,end,numberFor("PhxAMDFB",NULL,CFSTR("XingyaoWakeDPCD")),rc,state);
        fsync(fd);close(fd);
    }
}
