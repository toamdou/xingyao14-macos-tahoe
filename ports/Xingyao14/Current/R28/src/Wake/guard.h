#include <notify.h>
#include <mach/mach_time.h>
#include "policy.h"
static int displayToken,lockToken;
static int lastTimeout=-1;
static unsigned displayGeneration;
static long long numberFor(const char *cls,CFStringRef group,CFStringRef key){
    io_service_t s=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching(cls));
    if(!s)return -1;
    CFTypeRef obj=IORegistryEntryCreateCFProperty(s,group?group:key,NULL,0);
    IOObjectRelease(s);
    CFTypeRef value=group?(obj && CFGetTypeID(obj)==CFDictionaryGetTypeID()?CFDictionaryGetValue(obj,key):NULL):obj;
    long long result=-1;
    if(value && CFGetTypeID(value)==CFNumberGetTypeID())CFNumberGetValue(value,kCFNumberLongLongType,&result);
    if(obj)CFRelease(obj);
    return result;
}
static bool recentButton(void){
    long long press=numberFor("XingyaoPowerButton",NULL,CFSTR("XYDisplayPress"));
    uint64_t now=mach_absolute_time();
    mach_timebase_info_data_t timebase;
    return press>0 && (uint64_t)press<=now && mach_timebase_info(&timebase)==KERN_SUCCESS && timebase.numer &&
        now-press<=3000000000ULL*timebase.denom/timebase.numer;
}
static void displayEdge(void){
    const unsigned token=++displayGeneration, sleepGeneration=generation;
    const int previous=lastTimeout;
    const int frames=get("debug.nvaccel_iop_ok");
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,900*NSEC_PER_MSEC),dispatch_get_main_queue(),^{
        if(token!=displayGeneration || generation!=sleepGeneration || armed || panelPending ||
           access("/var/run/xy101.ready",F_OK) || !access("/Users/Shared/gpu/phxboot-off",F_OK) ||
           !access("/Users/Shared/gpu/xywake-off",F_OK) || !access("/var/db/phxboot.pending",F_OK) ||
           !access("/var/db/vcnboot.pending",F_OK) || get("debug.phx_hang_kills")!=0 ||
           get("debug.nvaccel_iop_fail")!=0 || get("debug.phxfb_zc_faults")!=0 ||
           flag("PhxS0ix",CFSTR("XingyaoFADTVerified"))!=1 || gpuSleeping())return;
        int state=(int)numberFor("IODisplayWrangler",CFSTR("IOPowerManagement"),CFSTR("CurrentPowerState"));
        int timeouts=get("debug.phxfb_deflash_tmo");
        lastTimeout=timeouts;
        if(state!=4)return;
        long long ns=numberFor("IOHIDSystem",NULL,CFSTR("HIDIdleTime"));
        int dark=get("debug.phxfb_bl_dark"),blank=flag("PhxAMDFB",CFSTR("XingyaoOLEDBlanked"));
        int end=get("debug.nvaccel_iop_ok");
        bool stalled=previous>=0 && timeouts>previous && get("debug.phxfb_deflash_last_ms")>=250;
        bool recover=xyRestoreNeeded(state,lid(),get("debug.phx_pm_state"),dark,blank,frames,end,recentButton()?0:(ns<0?-1:ns/1000000),stalled);
        os_log(OS_LOG_DEFAULT,"xywake display-only dark=%{public}d blank=%{public}d frames=%{public}d->%{public}d recover=%{public}d",dark,blank,frames,end,recover);
        if(recover)resumePair();
    });
}
static void watchDisplay(void){
    lastTimeout=get("debug.phxfb_deflash_tmo");
    // No recovery or assertions on lock. Collect only frame and power counters.
    uint32_t lr=notify_register_dispatch("com.apple.screenIsLocked",&lockToken,dispatch_get_main_queue(),^(int t){
        int start=get("debug.nvaccel_iop_ok");
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,1500*NSEC_PER_MSEC),dispatch_get_main_queue(),^{
            os_log(OS_LOG_DEFAULT,"xywake lock frames=%{public}d->%{public}d dark=%{public}d blank=%{public}d zc=%{public}d fail=%{public}d timeout=%{public}d",start,get("debug.nvaccel_iop_ok"),get("debug.phxfb_bl_dark"),flag("PhxAMDFB",CFSTR("XingyaoOLEDBlanked")),get("debug.phxfb_zerocopy"),get("debug.nvaccel_iop_fail"),get("debug.phxfb_deflash_tmo"));
        });
    });
    if(lr)syslog(LOG_ERR,"xywake lock notification error %u",lr);
    uint32_t rc=notify_register_dispatch("com.apple.iokit.hid.displayStatus",&displayToken,dispatch_get_main_queue(),^(int t){displayEdge();});
    if(rc)syslog(LOG_ERR,"xywake display notification error %u",rc);
}
