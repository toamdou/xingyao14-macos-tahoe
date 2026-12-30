// AX210 wake-only association. No radio cycling, network name or credentials on disk.
#import <Foundation/Foundation.h>
#import <CoreWLAN/CoreWLAN.h>
#include <dlfcn.h>
#include <net/if.h>
#include <net/if_media.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <sys/sysctl.h>
#include <signal.h>
#include <os/log.h>
@protocol WirelessJoin
- (void)activate;
- (void)invalidate;
- (void)setTrigger:(long long)trigger;
- (void)setMode:(long long)mode;
- (BOOL)performAutoJoinWithParameters:(id)parameters error:(NSError **)error;
@end
static int linkState(NSString *name) {
    if (!name || ![name hasPrefix:@"en"] || name.length>=IFNAMSIZ) return -1;
    struct ifmediareq media={0};
    strlcpy(media.ifm_name,name.UTF8String,sizeof(media.ifm_name));
    int fd=socket(AF_INET,SOCK_DGRAM,0);
    if(fd<0) return -1;
    int r=ioctl(fd,SIOCGIFMEDIA,&media); close(fd);
    if(r || !(media.ifm_status&IFM_AVALID))return -1;
    return !!(media.ifm_status&IFM_ACTIVE);
}
static int eligible(CWInterface *wifi, const char *port) {
    NSString *name=wifi.interfaceName;
    return name && [name isEqualToString:@(port)] && wifi.powerOn && linkState(name)==0;
}
static int join(CWInterface *wifi,const char *port,BOOL probe) {
    if(!dlopen("/System/Library/PrivateFrameworks/CoreWiFi.framework/CoreWiFi", RTLD_LOCAL|RTLD_LAZY))return 2;
    id<WirelessJoin> iface=[NSClassFromString(@"CWFInterface") new];
    id<WirelessJoin> params=[NSClassFromString(@"CWFAutoJoinParameters") new];
    if(![(id)iface respondsToSelector:@selector(activate)] || ![(id)iface respondsToSelector:@selector(invalidate)] ||
       ![(id)iface respondsToSelector:@selector(performAutoJoinWithParameters:error:)] ||
       ![(id)params respondsToSelector:@selector(setMode:)] || ![(id)params respondsToSelector:@selector(setTrigger:)])return 3;
    if(probe)return 0;
    @try {
        [iface activate]; [params setTrigger:8]; [params setMode:1];
        if(!eligible(wifi,port) || !access("/Users/Shared/gpu/wifi-rejoin-off",F_OK))return 4;
        NSError *error=nil;
        return [iface performAutoJoinWithParameters:params error:&error]?0:5;
    } @finally { [iface invalidate]; }
}
int main(int argc,char **argv){ @autoreleasepool { @try {
    signal(SIGTERM,SIG_DFL);
    alarm(52);
    CWInterface *wifi=[CWWiFiClient sharedWiFiClient].interface;
    if(argc==2 && !strcmp(argv[1],"--check")){
        printf("wireless=%d power=%d link=%d autojoin-api=%d\n",wifi!=nil,wifi.powerOn,linkState(wifi.interfaceName),join(wifi,"",YES));return 0;
    }
    if(argc!=3 || strcmp(argv[1],"--wake") || getuid()!=0)return 64;
    for(int i=0;i<3;i++) {
        usleep(i?15000000:1800000);
        if(getppid()==1 || !eligible(wifi,argv[2]) || !access("/Users/Shared/gpu/wifi-rejoin-off",F_OK))break;
        int rc=join(wifi,argv[2],NO);
        os_log(OS_LOG_DEFAULT,"xywake wireless autojoin attempt=%{public}d status=%{public}d",i+1,rc);
        if(rc>=2 && rc<=4)break;
    }
    return 0;
} @catch(NSException *ex) {return 70;} }}
