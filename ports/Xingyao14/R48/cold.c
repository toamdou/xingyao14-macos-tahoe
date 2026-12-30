#include <sys/sysctl.h>
#include <sys/wait.h>
#include <spawn.h>
#include <syslog.h>
#include <errno.h>
#include <signal.h>
#define GPU "/Users/Shared/gpu/"
#define HDMI GPU "hdmi/"
static char *image;
static size_t used;
static int xy_lock(int mode){return sysctlbyname("debug.xy48_training",NULL,NULL,&mode,sizeof(mode));}
static int xy_read(const char *name){uint64_t v=0;size_t n=sizeof v;return sysctlbyname(name,&v,&n,NULL,0)?-1:(int)v;}
static int xy_safe(void){
    return !access(GPU "zerocopy-off",F_OK) && !access(GPU "zcperm-disable",F_OK) &&
        access(GPU "xy48-off",F_OK) && access(GPU ".run/hdmid.lock",F_OK) &&
        access(HDMI "xy-hdmi-verified",F_OK) && access(HDMI "xy-dp-verified",F_OK) && access(HDMI "xy-dp2-verified",F_OK) &&
        xy_read("debug.phxfb_zerocopy")==0 && xy_read("debug.phx_pm_state")==1 &&
        xy_read("debug.phx_hang_kills")==0 && xy_read("debug.nvaccel_iop_fail")==0;
}
static int xy_firmware(void){
    char *args[]={GPU "phxctl/phxctl","loadfw",HDMI "dcn_3_1_4_dmcub.bin","256","350880","51","0x900000",NULL};
    char *env[]={"PATH=/usr/bin:/bin:/usr/sbin:/sbin",NULL};pid_t pid;int p[2];if(pipe(p))return 1;
    posix_spawn_file_actions_t a;posix_spawn_file_actions_init(&a);
    posix_spawn_file_actions_adddup2(&a,p[1],1);posix_spawn_file_actions_adddup2(&a,p[1],2);
    posix_spawn_file_actions_addclose(&a,p[0]);posix_spawn_file_actions_addclose(&a,p[1]);
    int rc=posix_spawn(&pid,args[0],&a,NULL,args,env);posix_spawn_file_actions_destroy(&a);close(p[1]);
    if(rc){close(p[0]);return 1;}
    int st=0;pid_t done=0;
    for(int i=0;i<200;i++){done=waitpid(pid,&st,WNOHANG);if(done==pid)break;usleep(10000);}
    if(done!=pid){if(done==0){kill(pid,SIGTERM);waitpid(pid,&st,WNOHANG);}close(p[0]);return 1;}
    char text[2048]={0};ssize_t n=read(p[0],text,sizeof(text)-1);close(p[0]);
    return n<=0 || !WIFEXITED(st) || WEXITSTATUS(st) || !strstr(text,"kr 0x00000000") || !strstr(text,"status 0x00000000");
}
