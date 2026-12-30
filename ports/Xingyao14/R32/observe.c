// User-session one-shot. No IOPM assertions, HID taps, images or sensor access.
#include <dispatch/dispatch.h>
#include <notify.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/sysctl.h>
#include <time.h>
static int displayToken, unlockToken, waiting, sawDark;
static long long val(const char *s){long long n=0;size_t size=sizeof(n);return sysctlbyname(s,&n,&size,0,0)?-1:n;}
static void record(const char *type){
 printf("%lld %s dark=%lld frames=%lld failures=%lld flip_ms=%lld reveal_ms=%lld timeout=%lld sleeps=%lld\n",(long long)time(NULL),type,val("debug.phxfb_bl_dark"),val("debug.nvaccel_iop_ok"),val("debug.nvaccel_iop_fail"),val("debug.phxfb_deflash_flip_ms"),val("debug.phxfb_deflash_last_ms"),val("debug.phxfb_deflash_tmo"),val("debug.phxs0ix_sleeps"));fflush(stdout);
}
static void confirm(void){
 if(val("debug.phxfb_bl_dark")==1){sawDark=1;return;}
 if(!sawDark || waiting || val("debug.phxfb_bl_dark")!=0)return;
 waiting=1;record("panel-on");
 dispatch_after(dispatch_time(DISPATCH_TIME_NOW,60*NSEC_PER_SEC),dispatch_get_main_queue(),^{
  record("follow-up");execl("/bin/bash","bash","-c","../R28/tmp/probe; /usr/bin/python3 -IB ../R30/trace.py | tail -15; /usr/bin/python3 -IB ../R28/wake-trace.py | tail -4",(char*)NULL);exit(1);
 });
}
static void displayEdge(void){
  record("display-edge");if(val("debug.phxfb_bl_dark")==1)sawDark=1;for(int ms=200;ms<=5000;ms*=5)dispatch_after(dispatch_time(DISPATCH_TIME_NOW,ms*NSEC_PER_MSEC),dispatch_get_main_queue(),^{confirm();});
}
#include "display.h"
int main(void){
 IONotificationPortRef port=IONotificationPortCreate(kIOMainPortDefault);
 if(!port || xyDisplaySubscribe(port))return 3;
 IONotificationPortSetDispatchQueue(port,dispatch_get_main_queue());
 if(notify_register_dispatch("com.apple.iokit.hid.displayStatus",&displayToken,dispatch_get_main_queue(),^(int token){displayEdge(); }))return 1;
 if(notify_register_dispatch("com.apple.sessionagent.screenIsUnlocked",&unlockToken,dispatch_get_main_queue(),^(int token){record("unlock");confirm();}))return 2;
 record("armed");if(val("debug.phxfb_bl_dark")==1)confirm();alarm(86400);dispatch_main();
}
