#include <IOKit/pwr_mgt/IOPM.h>
#ifndef kIOPMMessageClamshellStateChange
#define kIOPMMessageClamshellStateChange iokit_family_msg(sub_iokit_powermanagement,0x100)
#endif
#include "actions.h"
#include <sys/file.h>
#include <stdlib.h>
#define XY_CTL "/Users/Shared/gpu/ctl"
#define XY_PREF XY_CTL "/actions"
static io_object_t lidWatch;
static io_iterator_t buttonMatches;
static int previousLid=-1;
static int savedMode(void){
    int fd=open(XY_PREF,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0)return errno==ENOENT?0:-1;
    char b[5]={0};struct stat st;
    int n=(!fstat(fd,&st) && S_ISREG(st.st_mode) && !st.st_uid && !(st.st_mode&022))?(int)read(fd,b,4):-1;
    close(fd);
    if(n<2 || n>3 || b[n-1]!='\n' || b[0]<'0' || b[0]>'9' || (n==3 && (b[0]!='1'||b[1]<'0'||b[1]>'3')))return -1;
    int v=atoi(b);return (v&6)==6?-1:v;
}
static int driverMode(io_service_t button){
    if(!button)return -1;
    CFTypeRef o=IORegistryEntryCreateCFProperty(button,CFSTR("XYActions"),NULL,0);
    int v=-1;if(o && CFGetTypeID(o)==CFNumberGetTypeID())CFNumberGetValue(o,kCFNumberIntType,&v);
    if(o)CFRelease(o);return v;
}
static int applyMode(io_service_t button,int mode){
    if(mode<0 || mode>13 || (mode&6)==6 || driverMode(button)<0)return -1;
    CFNumberRef value=CFNumberCreate(NULL,kCFNumberIntType,&mode);if(!value)return -1;
    kern_return_t kr=IORegistryEntrySetCFProperty(button,CFSTR("XYActions"),value);
    CFRelease(value);return kr==KERN_SUCCESS && driverMode(button)==mode?0:-1;
}
static int changeMode(const char *key,const char *value){
    if(geteuid()!=0 || lid()!=0)return 1;
    int lock=open(XY_CTL,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);struct stat st;
    if(lock<0 || fstat(lock,&st) || st.st_uid || (st.st_mode&022) || flock(lock,LOCK_EX|LOCK_NB))return 1;
    int old=savedMode(),next=actionChange(old,key,value);if(next<0)return 2;
    io_service_t button=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("XingyaoPowerButton"));
    if(!button)return 3;
    int running=driverMode(button);
    char name[]=XY_PREF ".XXXXXX";int fd=mkstemp(name);if(fd<0)return 4;
    int ok=dprintf(fd,"%d\n",next)>0 && !fchmod(fd,0644) && !fsync(fd);close(fd);
    if(ok && running>=0)ok=!applyMode(button,next);
    if(!ok || rename(name,XY_PREF)){
        if(running>=0 && driverMode(button)!=running)applyMode(button,running);
        unlink(name);return 5;
    }
    IOObjectRelease(button);close(lock);return savedMode()==next?0:6;
}
static void configureButton(void *ctx,io_iterator_t iter){
    io_service_t button;
    while((button=IOIteratorNext(iter))){
        int mode=savedMode();
        if(mode>=0 && driverMode(button)!=mode && applyMode(button,mode))syslog(LOG_WARNING,"xywake policy pending");
        IOObjectRelease(button);
    }
}
static int liveMode(void){return (int)numberFor("XingyaoPowerButton",NULL,CFSTR("XYActions"));}
static void lidChanged(void *ctx,io_service_t service,natural_t msg,void *arg){
    if(msg!=kIOPMMessageClamshellStateChange)return;
    int now=lid(),prior=previousLid;if(now<0)return;previousLid=now;
    if(prior==now || prior<0 || armed || !safeRuntime())return;
    int mode=liveMode();
    enum LidEvent event=lidEvent(mode,prior,now,flag("IOPMrootDomain",CFSTR("AppleClamshellCausesSleep")));
    if(event==NoEvent || lid()!=now)return;
    if(event==SystemSleep){
        // Only on a fresh physical close with an explicit opt-in and no native sleep.
        io_connect_t pm=IOPMFindPowerManagement(kIOMainPortDefault);
        if(pm){
            if(lid()==1 && liveMode()==mode && flag("IOPMrootDomain",CFSTR("AppleClamshellCausesSleep"))==0){
                IOReturn result=IOPMSleepSystem(pm);
                syslog(LOG_NOTICE,"xywake close sleep rc=%x",result);
            }
            IOServiceClose(pm);
        }
        return;
    }
    io_service_t wr=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("IODisplayWrangler"));
    if(wr){
        if(lid()==now && liveMode()==mode){
            kern_return_t rc=IORegistryEntrySetCFProperty(wr,CFSTR("IORequestIdle"),event==DisplayOff?kCFBooleanTrue:kCFBooleanFalse);
            syslog(LOG_NOTICE,"xywake lid edge=%d rc=%x",event,rc);
        }
        IOObjectRelease(wr);
    }
}
static void watchLid(IONotificationPortRef port){
    io_service_t pm=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("IOPMrootDomain"));if(!pm)return;
    previousLid=lid();
    kern_return_t rc=IOServiceAddInterestNotification(port,pm,kIOGeneralInterest,lidChanged,NULL,&lidWatch);
    IOObjectRelease(pm);if(rc)return;
    rc=IOServiceAddMatchingNotification(port,kIOFirstMatchNotification,IOServiceMatching("XingyaoPowerButton"),configureButton,NULL,&buttonMatches);
    if(!rc)configureButton(NULL,buttonMatches);
    syslog(LOG_NOTICE,"xywake lid subscription rc=%x",rc);
}
