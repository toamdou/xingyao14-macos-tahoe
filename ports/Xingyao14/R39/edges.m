#import <AppKit/AppKit.h>
#include <sys/sysctl.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
// Passive notifications only. Never delay a sleep acknowledgement or read hardware registers.
static int fd;
static long long value(const char *key) {
    int64_t n=0;size_t size=sizeof n;
    if(sysctlbyname(key,&n,&size,NULL,0))return -1;
    return size==4?(int32_t)n:n;
}
static void record(const char *tag) {
    struct stat st;
    if(fstat(fd,&st)||st.st_size>1024*1024)exit(0);
    dprintf(fd,"%lld %s dark=%lld frames=%lld iopFail=%lld kills=%lld type=%lld sleeps=%lld awake=%lld stage=%lld fence=%lld pep=%lld entry=%lld exit=%lld kbBefore=%lld kbAfter=%lld d3=%lld dcn=%lld vcn=%lld hint=%lld s0i3_us=%lld\n",
        (long long)time(NULL),tag,value("debug.phxfb_bl_dark"),value("debug.nvaccel_iop_ok"),value("debug.nvaccel_iop_fail"),value("debug.phx_hang_kills"),value("debug.phxs0ix_last_sleep_type"),value("debug.phxs0ix_sleeps"),value("debug.phx_deep_idle_wakes"),value("debug.phx_wake_stage"),value("debug.phx_wake_fence_ok"),value("debug.xy32_pep_stage"),value("debug.xy24_entered"),value("debug.xy24_exited"),value("debug.xy24_kb_sleep"),value("debug.xy24_kb_wake"),value("debug.phxs0ix_d3hot"),value("debug.phx_pm_dcn_s0i3"),value("debug.phx_pm_vcn_s0i3"),value("debug.phxs0ix_oshint"),value("debug.phxs0ix_s0i3_last_us"));
    fsync(fd);
}
int main(int argc,const char **argv){@autoreleasepool{
    if(argc!=2)return 2;
    fd=open(argv[1],O_WRONLY|O_APPEND|O_NOFOLLOW|O_CREAT|O_CLOEXEC,0600);
    if(fd<0)return 3;
    NSNotificationCenter *center=NSWorkspace.sharedWorkspace.notificationCenter;
    NSDictionary *events=@{NSWorkspaceScreensDidSleepNotification:@"screen-off",NSWorkspaceScreensDidWakeNotification:@"screen-on",NSWorkspaceWillSleepNotification:@"will-sleep",NSWorkspaceDidWakeNotification:@"did-wake",NSWorkspaceWillPowerOffNotification:@"power-off"};
    for(NSString *name in events){
        [center addObserverForName:name object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
            record([events[note.name] UTF8String]);
            if([note.name isEqualToString:NSWorkspaceDidWakeNotification] || [note.name isEqualToString:NSWorkspaceScreensDidWakeNotification])
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW,8*NSEC_PER_SEC),dispatch_get_main_queue(),^{record("follow-up");});
        }];
    }
    record("session");[[NSRunLoop mainRunLoop] run];return 0;
}}
