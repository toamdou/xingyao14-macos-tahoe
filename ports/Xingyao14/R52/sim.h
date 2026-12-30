#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <Block.h>
#include "wake42.h"
#include "timeline.h"
typedef int CFRunLoopTimerRef,IOReturn,io_service_t,natural_t;
static int armed,cycle,requested,wasClosed,powered,ticks,baseline,aid,closed,count,requests;
static unsigned generation;
static int period,clockms,frameAt,gpuAt,firstLight=-1,firstRequest=-1,waiting,down,restores,attempts,pairs,failed,pm,key,pin=-1;
static int get(const char *k){
 if(strstr(k,"sleeps"))return count; if(strstr(k,"idle_wakes"))return clockms>=gpuAt?count:0;
 if(strstr(k,"iop_ok"))return 32684+(clockms>=frameAt?((2+(clockms-frameAt)/100)):0);
 if(strstr(k,"pm1_sts"))return pm;
 if(strstr(k,"xy47_key"))return key;
 if(strstr(k,"hang_kills")||strstr(k,"bl_dark")||strstr(k,"zerocopy"))return 0;
 if(strstr(k,"dcn_s0i3"))return 127;
 return 1;
}
static int mockctl(const char*k,char*b,size_t*n,void*v,size_t z){if(b)snprintf(b,*n,"x | wake: wp0=0x%08x wp8=0x%08x",pin==0?0x10000000:0,pin==8?0x10000000:0);return 0;}
#define sysctlbyname mockctl
#define syslog(...) ((void)0)
#define os_log(...) ((void)0)
#define liveMode() 0
static int lid(void){return closed;}
#define IOPMAssertionDeclareUserActivity(...) (requests++,aid=1,0)
#define IOPMAssertionRelease(x) ((void)0)
#define IOServiceGetMatchingService(...) 0
#define IORegistryEntrySetCFProperty(...) ((void)0)
#define IOObjectRelease(x) ((void)0)
#define finish() (armed=aid=0)
#define flag(...) 1
#define access(...) 1
#define gpuSleeping() (clockms<gpuAt)
#define usleep(us) (clockms+=(us)/1000)
#define NSEC_PER_SEC 1000
#define dispatch_time(x,y) (clockms+(y))
#define dispatch_get_main_queue() 0
typedef void (^Task)(void);
static Task tasks[64];static int dates[64],nt;
static void dispatch_after(int date,int queue,Task cb){assert(nt<64);dates[nt]=date;tasks[nt++]=Block_copy(cb);}
static void run(int until){for(;;){int j=-1;for(int i=0;i<nt;i++)if(tasks[i]&&dates[i]<=until&&(j<0||dates[i]<dates[j]))j=i;if(j<0)break;if(clockms<dates[j])clockms=dates[j];tasks[j]();Block_release(tasks[j]);tasks[j]=NULL;}if(clockms<until)clockms=until;}
#define XY_PANEL_RESUME 1
enum{kIOMessageCanSystemSleep,kIOMessageSystemWillSleep,kIOMessageSystemWillNotSleep,kIOMessageSystemHasPoweredOn};
#define IOAllowPowerChange(...) ((void)0)
#define CFRunLoopTimerSetNextFireDate(...) ((void)0)
#define lamp(x) ((void)0)
#define pauseExt() ((void)0)
#define resumeExt() ((void)0)
#define beforeSleep() ((void)0)
#define cancelJoin() ((void)0)
#define afterWake() ((void)0)
#define safeRuntime() 1
#define retained(...) ((void)0)
#define watchSpin(...) ((void)0)
#define restore() ((void)0)
#define timer 0
static int xy51_sleep(void){down=1;return 1;}
static int xy51_restore(void){restores++;if(failed)return -1;waiting=1;down=0;return 1;}
static void xy51_reveal(void){if(!waiting)return;attempts++;assert(!closed&&clockms>=frameAt);if(firstRequest<0)firstRequest=clockms;waiting=0;firstLight=clockms;}
static void xy51_finish(void){}
static void resumePair(void){pairs++;}
