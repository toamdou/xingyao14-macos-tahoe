// Retained SDC4203 only. An initial setPowerState(1) can leave stale flags.
static int requested55,observed55,issued55,first55,done55;
static void record55(int step){
    int fd=open("/var/root/Xingyao-R54/wakeguard/edges.log",O_WRONLY|O_CREAT|O_APPEND|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return;
    if(lseek(fd,0,SEEK_END)>131072)(void)ftruncate(fd,0);
    dprintf(fd,"%lld step=%d gen=%u cycle=%d/%d gpu=%d/%d fence=%d stage=%d frames=%d/%d lid=%d dark=%d powered=%d issued=%d\n",(long long)time(NULL),step,generation,cycle,get("debug.phxs0ix_sleeps"),prevGpuWakes,get("debug.phx_deep_idle_wakes"),get("debug.phx_wake_fence_ok"),get("debug.phx_wake_stage"),baseline,get("debug.nvaccel_iop_ok"),lid(),get("debug.phxfb_bl_dark"),powered,issued55);
    close(fd);
}
static int ready55(int current,int wakes,int fence,int stage,int open,int user,int healthy){
    return user && healthy && open && cycle>=0 && current>cycle && prevGpuWakes>=0 && wakes>prevGpuWakes &&
        fence>0 && (fence&1) && stage>=0 && stage<=2;
}
static void step55(unsigned epoch,int delay){
    if(epoch!=generation || done55 || xy48valid || get("debug.phx_pm_dcn_s0i3")!=3)return;
    int current=get("debug.phxs0ix_sleeps");
    if(observed55>=0 && current!=observed55)return;
    if(delay==1 || delay==5 || delay==16)record55(delay);
    int display=numberFor("IODisplayWrangler",CFSTR("IOPowerManagement"),CFSTR("CurrentPowerState"))==4;
    if(!ready55(current,get("debug.phx_deep_idle_wakes"),get("debug.phx_wake_fence_ok"),get("debug.phx_wake_stage"),lid()==0,
        requested55 || display,safeRuntime() && get("debug.phx_pm_state")==1 && get("debug.phxfb_zerocopy")==0 &&
        get("debug.phxfb_zc_faults")==0 && flag("PhxAMDFB",CFSTR("XY48Panel"))==1 && !gpuSleeping()))return;
    observed55=current;
    int frames=get("debug.nvaccel_iop_ok");
    if(frames<0 || baseline<0)return;
    if(!issued55){first55=frames;restore();resumeExt();}
    if(issued55 && frames>first55 && display && get("debug.phxfb_bl_dark")==0){
        if(flag("PhxAMDFB",CFSTR("XingyaoOLEDBlanked"))==1 && (delay==2 || delay==5 || delay==10 || delay==16))retained(epoch,first55,delay);
        if(flag("PhxAMDFB",CFSTR("XingyaoOLEDBlanked"))==0){done55=1;record55(100);}
        return;
    }
    if(!issued55 || (frames==first55 && issued55<3 && (delay==4 || delay==9))){
        ++issued55;record55(20+issued55);resumePair();
    }
}
static void schedule55(unsigned epoch){
    for(int i=1;i<=16;i++)dispatch_after(dispatch_time(DISPATCH_TIME_NOW,i*NSEC_PER_SEC),dispatch_get_main_queue(),^{step55(epoch,i);});
}
