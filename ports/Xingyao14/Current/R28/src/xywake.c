#include <limits.h>
// P916F adaptation of the phxs0ixd sleep guards and DarkWake promotion.
#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/IOMessage.h>
#include <IOKit/pwr_mgt/IOPMLib.h>
#include <sys/sysctl.h>
#include <syslog.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
#include <dispatch/dispatch.h>
#include <spawn.h>
#include <sys/wait.h>
#include <errno.h>
static unsigned generation;
// Queue only two checks. Never block IOKit power acknowledgements on ps or sample.
static void watchSpin(unsigned token,int second){
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,second*NSEC_PER_SEC),dispatch_get_main_queue(),^{
        if(token!=generation) return;
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),^{
            char *argv[]={"/bin/bash","/Users/Shared/gpu/xy-spin.sh",NULL};
            char *env[]={"PATH=/usr/bin:/bin:/usr/sbin:/sbin","LC_ALL=C",NULL};
            pid_t child; int status=0;
            int err=posix_spawn(&child,argv[0],NULL,NULL,argv,env);
            if(err){ syslog(LOG_ERR,"xywake spin probe launch failed %d",err); return; }
            pid_t done;
            do { done=waitpid(child,&status,0); } while(done<0 && errno==EINTR);
            if(done==child && WIFEXITED(status) && WEXITSTATUS(status)==0){
                dispatch_async(dispatch_get_main_queue(),^{
                    if(token==generation) ++generation;
                    syslog(LOG_NOTICE,"xywake captured WindowServer spin at +%ds",second);
                });
            }
        });
    });
}
static io_connect_t root;
static int cycle,armed,period,ticks,baseline,requested,wasClosed,powered;
static IOPMAssertionID aid;
static CFRunLoopTimerRef timer;
static int get(const char *key) {
    uint64_t x=0; size_t n=sizeof(x);
    if(sysctlbyname(key,&x,&n,NULL,0))return -1;
    if(n==4)return (int)(uint32_t)x;
    return n==8 && x<=INT_MAX ? (int)x : -1;
}
static int flag(const char *cls, CFStringRef key) {
    io_service_t s=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching(cls));
    if(!s) return -1;
    CFTypeRef v=IORegistryEntryCreateCFProperty(s,key,NULL,0);
    IOObjectRelease(s);
    int result=v==kCFBooleanTrue?1:v==kCFBooleanFalse?0:-1;
    if(v) CFRelease(v);
    return result;
}
static int lid(void){ return flag("IOPMrootDomain",CFSTR("AppleClamshellState")); }
#ifdef XY_PANEL_RESUME
#include "Wake/panel.h"
#endif
static void restore(void){
    if(period>0 && get("debug.phx_pm_ms")==0 && sysctlbyname("debug.phx_pm_ms",NULL,NULL,&period,sizeof(period))) {
        syslog(LOG_ERR,"xywake cannot restore PM period"); return;
    }
    period=0;
}
static void finish(void){
    restore(); armed=0;
    if(aid) { IOPMAssertionRelease(aid); aid=0; }
    CFRunLoopTimerSetNextFireDate(timer,CFAbsoluteTimeGetCurrent()+1e8);
}
static void check(CFRunLoopTimerRef t,void *ctx){
    if(!armed) return;
    int now=get("debug.phxs0ix_sleeps"),pm=get("debug.phxs0ix_pm1_sts_wake");
    if(!powered && now<=cycle) return;
    int frames=get("debug.nvaccel_iop_ok"),closed=lid();
    char b[1024]={0}; size_t n=sizeof(b)-1; unsigned w=0;
    if(!sysctlbyname("debug.phxs0ix_gpio_diag",b,&n,NULL,0)) {
        char *p=strstr(b," w0=0x"); if(p) sscanf(p," w0=0x%x",&w);
    }
    // A shared EC GPE alone is not evidence of user input. Never promote an RTC-only wake.
    if(now>cycle && closed==0 && !requested && ((pm>=0 && pm<65535 && (pm&256)) ||
       (w!=0xffffffff && (w&1)) || wasClosed==1)) {
        requested=1;
        IOReturn r=IOPMAssertionDeclareUserActivity(CFSTR("Xingyao power button or lid"),kIOPMUserActiveLocal,&aid);
        syslog(LOG_NOTICE,"xywake user activity 0x%x",r);
    }
    if(ticks==0 || ticks==8 || ticks==31)
        syslog(LOG_NOTICE,"xywake tick=%d cycle=%d->%d lid=%d pm=%x gpio=%x gpe=%x frames=%d->%d fence=%d vcn=%d s0i3_ms=%d",ticks,cycle,now,closed,pm,w,get("debug.phxs0ix_gpe0_sts_wake"),baseline,frames,get("debug.phx_wake_fence_ok"),get("debug.phxvcn"),get("debug.phxs0ix_s0i3_last_ms"));
    if(ticks==8 && requested && closed==0 && frames>=0 && frames==baseline) {
        io_service_t wr=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("IODisplayWrangler"));
        if(wr){ IORegistryEntrySetCFProperty(wr,CFSTR("IORequestIdle"),kCFBooleanFalse); IOObjectRelease(wr); }
    }
    if(++ticks>=32) finish();
}
static void power(void *ctx,io_service_t service,natural_t msg,void *arg){
    switch(msg){
    case kIOMessageCanSystemSleep: IOAllowPowerChange(root,(long)arg); break;
    case kIOMessageSystemWillSleep:
        ++generation;
        finish(); cycle=get("debug.phxs0ix_sleeps"); wasClosed=lid();
        baseline=get("debug.nvaccel_iop_ok"); ticks=requested=powered=0;
        if(cycle>=0 && get("debug.phxs0ix_ready")==1 && get("debug.phx_deep_idle_resume")==1 &&
           flag("PhxS0ix",CFSTR("XingyaoFADTVerified"))==1 && access("/var/db/phxboot.pending",F_OK)!=0){
            int zero=0,ms=get("debug.phx_pm_ms");
            if(ms>0 && !sysctlbyname("debug.phx_pm_ms",NULL,NULL,&zero,sizeof(zero))) period=ms;
            armed=1;
            CFRunLoopTimerSetNextFireDate(timer,CFAbsoluteTimeGetCurrent()+0.25);
        }
#ifdef XY_PANEL_RESUME
        panelSleep(armed);
#endif
        IOAllowPowerChange(root,(long)arg); break;
    case kIOMessageSystemWillNotSleep:
#ifdef XY_PANEL_RESUME
        panelCancel();
#endif
        finish(); break;
    case kIOMessageSystemHasPoweredOn:
#ifdef XY_PANEL_RESUME
        panelWake();
#endif
        powered=1; restore(); if(armed) check(timer,NULL);
        ++generation; watchSpin(generation,10); watchSpin(generation,20); break;
    }
}
#include "Wake/guard.h"
int main(void){
    IONotificationPortRef port=NULL; io_object_t notifier=0;
    root=IORegisterForSystemPower(NULL,&port,power,&notifier); if(!root) return 1;
    timer=CFRunLoopTimerCreate(NULL,CFAbsoluteTimeGetCurrent()+1e8,.25,0,0,check,NULL);
    CFRunLoopAddTimer(CFRunLoopGetCurrent(),timer,kCFRunLoopDefaultMode);
    CFRunLoopAddSource(CFRunLoopGetCurrent(),IONotificationPortGetRunLoopSource(port),kCFRunLoopDefaultMode);
    signal(SIGTERM,SIG_IGN);
    dispatch_source_t term=dispatch_source_create(DISPATCH_SOURCE_TYPE_SIGNAL,SIGTERM,0,dispatch_get_main_queue());
    dispatch_source_set_event_handler(term,^{ finish(); exit(0); }); dispatch_resume(term);
    watchDisplay();
    CFRunLoopRun(); finish(); return 0;
}
