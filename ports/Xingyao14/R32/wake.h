// Only an active, associated link at sleep qualifies for autojoin after wake.
#include <net/if.h>
#include <net/if_media.h>
#include <sys/ioctl.h>
#include <os/log.h>
#include <sys/stat.h>
static char wireless[IFNAMSIZ];
static pid_t joining;
static int mediaBefore, mmBefore, zcBefore;
static int safeRuntime(void) {
    return access("/var/run/xy101.ready",F_OK)==0 && access("/var/db/phxboot.pending",F_OK)!=0 &&
        access("/var/db/vcnboot.pending",F_OK)!=0 && access("/Users/Shared/gpu/phxboot-off",F_OK)!=0 &&
        access("/Users/Shared/gpu/xywake-off",F_OK)!=0 && get("debug.phx_hang_kills")==0 && get("debug.nvaccel_iop_fail")==0;
}
static void cancelJoin(void){
    if(joining>0){kill(joining,SIGTERM); joining=0;}
    wireless[0]=0;
}
static void sampleLink(void){
    io_iterator_t it=0;
    if(IOServiceGetMatchingServices(kIOMainPortDefault,IOServiceMatching("AirportItlwmEthernetInterface"),&it))return;
    io_service_t s;
    while((s=IOIteratorNext(it))){
        CFTypeRef name=IORegistryEntryCreateCFProperty(s,CFSTR("BSD Name"),NULL,0);
        IOObjectRelease(s);
        char port[IFNAMSIZ]={0};
        if(name && CFGetTypeID(name)==CFStringGetTypeID()) CFStringGetCString(name,port,sizeof port,kCFStringEncodingASCII);
        if(name)CFRelease(name);
        if(strncmp(port,"en",2) || !port[2] || strspn(port+2,"0123456789")!=strlen(port+2))continue;
        int fd=socket(AF_INET,SOCK_DGRAM,0);if(fd<0)break;
        struct ifmediareq m={0};strlcpy(m.ifm_name,port,sizeof m.ifm_name);
        if(!ioctl(fd,SIOCGIFMEDIA,&m) && (m.ifm_status&(IFM_ACTIVE|IFM_AVALID))==(IFM_ACTIVE|IFM_AVALID))strlcpy(wireless,port,sizeof wireless);
        close(fd);
    }
    IOObjectRelease(it);
}
static void beforeSleep(void){
    cancelJoin();
    mediaBefore=get("debug.phxvcn"); mmBefore=get("debug.phxmmvm"); zcBefore=get("debug.phxfb_zerocopy");
    if(!safeRuntime())return;
    // A running lease owner handles any re-arm after wake. Never clear a fuse.
    if(zcBefore==1){
        int off=0;
        int rc=sysctlbyname("debug.phxfb_zerocopy",NULL,NULL,&off,sizeof off);
        os_log(OS_LOG_DEFAULT,"xywake scanout pause rc=%{public}d readback=%{public}d",rc,get("debug.phxfb_zerocopy"));
    }
    sampleLink();
}
static void afterWake(void){
    if(!safeRuntime())return;
    if(wireless[0] && joining==0){
        char *args[]={"/Users/Shared/gpu/xy-wifi-wake","--wake",wireless,NULL};
        char *env[]={"PATH=/usr/bin:/bin:/usr/sbin:/sbin",NULL};
        pid_t child;
        posix_spawnattr_t attr;
        if(posix_spawnattr_init(&attr))return;
        sigset_t signals; sigemptyset(&signals); sigaddset(&signals,SIGTERM);
        int error=posix_spawnattr_setsigdefault(&attr,&signals) || posix_spawnattr_setflags(&attr,POSIX_SPAWN_SETSIGDEF) || posix_spawn(&child,args[0],NULL,&attr,args,env);
        posix_spawnattr_destroy(&attr);
        if(!error){
            joining=child;
            dispatch_source_t proc=dispatch_source_create(DISPATCH_SOURCE_TYPE_PROC,child,DISPATCH_PROC_EXIT,dispatch_get_main_queue());
            dispatch_source_set_event_handler(proc,^{
                while(waitpid(child,NULL,0)<0 && errno==EINTR){}
                if(joining==child)joining=0;
                dispatch_source_cancel(proc);dispatch_release(proc);
            });dispatch_resume(proc);
        }
        wireless[0]=0;
    }
    unsigned token=generation;
    for(int delay=1;delay<=16;delay*=4){
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,delay*NSEC_PER_SEC),dispatch_get_main_queue(),^{
            if(token!=generation || !safeRuntime())return;
            int media=get("debug.phxvcn"),mm=get("debug.phxmmvm");
            os_log(OS_LOG_DEFAULT,"xywake +%{public}d vcn=%{public}d->%{public}d mm=%{public}d->%{public}d zc=%{public}d->%{public}d fence=%{public}d frames=%{public}d dark=%{public}d s0i3ms=%{public}d",delay,mediaBefore,media,mmBefore,mm,zcBefore,get("debug.phxfb_zerocopy"),get("debug.phx_wake_fence_ok"),get("debug.nvaccel_iop_ok"),get("debug.phxfb_bl_dark"),get("debug.phxs0ix_s0i3_last_ms"));
            // Let the existing guarded local.vcnboot job own all firmware changes.
            if(delay==4 && mediaBefore==1 && mmBefore==1 && media==0 && get("debug.phx_pm_state")==1 &&
               access("/Users/Shared/gpu/vcnup/off",F_OK) && access("/Library/GPUBundles/phxva-off",F_OK)){
                int fd=open("/Users/Shared/gpu/repair-media",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
                if(fd>=0)close(fd);
            }
        });
    }
}
