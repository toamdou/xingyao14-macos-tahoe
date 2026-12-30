#include <os/log.h>
static int panelPending,prevGpuWakes;
static void panelCancel(void){ panelPending=0; }
static void panelSleep(int enabled){
    panelPending=enabled;
    prevGpuWakes=get("debug.phx_deep_idle_wakes");
}
static int gpuSleeping(void){
    io_service_t s=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("PhxBringup"));
    if(!s) return 0;
    io_registry_entry_t parent=0;
    kern_return_t kr=IORegistryEntryGetParentEntry(s,kIOServicePlane,&parent);
    IOObjectRelease(s);
    if(kr!=KERN_SUCCESS || !parent) return 0;
    CFTypeRef v=IORegistryEntryCreateCFProperty(parent,CFSTR("phx-gpu-sleeping"),NULL,0);
    IOObjectRelease(parent);
    int asleep=v==kCFBooleanTrue;
    if(v) CFRelease(v);
    return asleep;
}
static void resumePair(void){
    int one=1,nine=9;
    int fb=sysctlbyname("debug.phxfb_wake",NULL,NULL,&one,sizeof(one))?errno:0;
    int dm=sysctlbyname("debug.nvaccelfb",NULL,NULL,&nine,sizeof(nine))?errno:0;
    os_log(OS_LOG_DEFAULT,"xywake forceWake errno=%{public}d resumeDisplay errno=%{public}d",fb,dm);
}
#include "resume.h"
static void panelWake(void){
    if(!panelPending) return;
    panelCancel();
    // phxs0ixd.c: poweredOn, including aborted sleep / brief DarkWake.
    int slept=get("debug.phxs0ix_sleeps")>cycle;
    for(int i=0;i<60;i++){
        if(get("debug.phx_deep_idle_wakes")>prevGpuWakes) break;
        if(!slept) slept=get("debug.phxs0ix_sleeps")>cycle;
        if(i>=6 && !slept && !gpuSleeping()) break;
        usleep(50000);
    }
    int base=get("debug.nvaccel_iop_ok");
    int end=resumeFrames(base);
    os_log(OS_LOG_DEFAULT,"xywake resumeDisplay frames=%{public}d->%{public}d",base,end);
}
