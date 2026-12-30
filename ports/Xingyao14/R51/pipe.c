#include <time.h>
#define PENDING "/var/db/xy51-display.pending"
#define BUSY "/var/run/xy51-display"
static int down,held,waiting,savedGfx=-1;
static void resumeGfx(void){
    if(savedGfx==1){int one=1;sysctlbyname("debug.phx_pm_gfxoff",NULL,NULL,&one,sizeof one);}
    savedGfx=-1;
}
static void trace51(const char *phase,int result){
    int fd=open("/var/root/Xingyao-R51/pipe.log",O_WRONLY|O_APPEND|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return;
    if(lseek(fd,0,SEEK_END)>262144)(void)ftruncate(fd,0);
    dprintf(fd,"%lld %s rc=%d io=%d down=%d waiting=%d sleeps=%d\n",(long long)time(NULL),phase,result,ioerr,down,waiting,xy_read("debug.phxs0ix_sleeps"));fsync(fd);close(fd);
}
static int put51(const char *key,int value){return sysctlbyname(key,NULL,NULL,&value,sizeof value)||xy_read(key)!=value;}
static void release51(void){if(held){xy_lock(0);held=0;}}
static void fallback51(void){
    resumeGfx();release51();put51("debug.phx_pm_dcn_s0i3",3);put51("debug.phx_pm_vcn_s0i3",0);
    unlink(BUSY);
}
static int take51(void){if(!held)held=!xy_lock(1);return held;}
static int stable51(void){
    unsigned frame=rd(0x500c);
    for(int i=0;i<40&&!ioerr;i++){
        usleep(1000);unsigned next=rd(0x500c);
        if(next!=frame && next!=~0u && frame!=~0u && !ioerr)return 1;
    }
    return 0;
}
static int home51(void){return xy_home() && rd(0x3ac7)==2879 && !ioerr;}
static int live51(void){return rd(0x5001)==0x11201 && rd(0x55cc)==0x10201 && (rd(0x63d4)&16) && !ioerr;}
static int scan51(void){
    // Firmware handoff leaves INUSE zero. EARLIEST and the programmed base
    // both identify VMID0 at 0x80_00000000. A relatch can populate INUSE.
    unsigned high=rd(0x3ae2);
    return (high==0 || high==128) && rd(0x3ae1)==0 && rd(0x3ae6)==128 && rd(0x3ae5)==0 &&
        rd(0x3ac9)==0 && rd(0x3acb)==128 && rd(0x3aca)==0 && !ioerr;
}
static int lock51(void){uint8_t l[3]={0};return !dpcd0_rd(0x202,l,3)&&l[0]==119&&l[1]==119&&(l[2]&1)&&l[2]!=255&&!ioerr;}
static int make51(const char *file){int fd=open(file,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);if(fd<0)return 0;fsync(fd);close(fd);return 1;}
static int stage51(void){
    if(!home51()||!live51()||xy_external()||!stable51()||!scan51()||rd(0x3a8c)||ioerr)return -1;
    for(unsigned i=0;i<sizeof auxRegs/sizeof *auxRegs;i++){
        auxValues[i]=rd(auxRegs[i]);if(ioerr||auxValues[i]==~0u)return -2;
    }
    if(!take51()||!lock51())return -3;
    uint8_t sink[32]={},cfg[11]={},idx=0,oled=0;
    if(dpcd0_rd(0,sink,32)||dpcd0_rd(0x100,cfg,11)||dpcd0_rd(0x115,&idx,1)||dpcd0_rd(0x317,&oled,1)||
       idx!=3||cfg[0]||cfg[1]!=0x84||!(cfg[10]&1)||!(sink[2]&64)||!(sink[13]&1)||
       sink[22]+256* sink[23]!=40500||(oled&17)!=17||ioerr)return -4;
    if(!make51(PENDING))return -5;
    if(!make51(BUSY)){unlink(PENDING);return -6;}
    if(dpcd0_wr1(0x32f,0)||ioerr){unlink(PENDING);return -7;}
    down=1;
    int rc=edp_suspend();
    if(rc||ioerr||(rd(0x63d4)&17)||(rd(0x55cc)&1)||(rd(0x5001)&1)||ioerr)return -8;
    return 1;
}
int xy51_sleep(void){
    if(down)return 1;
    if(waiting){fallback51();waiting=0;return 0;}
    waiting=0;xy48_save();int rc=-10;
    if(image&&used&&xy_safe()&&!open_kext()){
        rc=stage51();IOServiceClose(conn);conn=0;
    }
    trace51("suspend",rc);
    if(!down){fallback51();xy_lock(2);}
    return down;
}
static int restore51(void){
    if(xy_external()||ioerr)return -1;
    if(home51()&&live51()&&stable51()&&lock51())return 1;
    if(ioerr)return -2;
    if(rd(0x55cc)&1){wr(0x55cc,rd(0x55cc)&~1u,"stop stale stream");usleep(16000);}
    if(rd(0x5001)&1){wr(0x5001,rd(0x5001)&~1u,"stop stale OTG");usleep(16000);}
    if(ioerr||edp_clks()||ioerr||xy_firmware()||start(HDMI "vbios.bin")||ioerr)return -3;
    uint64_t init[8]={0x0000000104000348ull};
    if(cmdw(init)||edp_panel_vdd_on()||ioerr)return -4;
    uint8_t caps[32]={},oled=0;
    if(dpcd0_wr1(0x600,1))return -5;
    usleep(10000);
    if(dpcd0_rd(0,caps,32)||dpcd0_rd(0x317,&oled,1)||(oled&17)!=17||
       (caps[2]&0xdf)!=0xc4||!(caps[13]&1)||caps[22]+256*caps[23]!=40500||(caps[14]&127)>4)return -6;
    if(edp_warmup()||ioerr)return -7;
    int trained=0;
    for(int attempt=0;attempt<3&&!ioerr;attempt++){
        if(attempt)usleep(50000);
        if(xy_firmware()||start(HDMI "vbios.bin")||ioerr||edp_globals("memory")||edp_dccg("memory")||ioerr)return -8;
        if(rd(0x3935)!=0x8000||rd(0x3936)!=0x807f||rd(0x3937)!=0x800||rd(0x397b)!=0x303)return -9;
        pre();if(!ioerr&&!edp_train()&&lock51()){trained=1;break;}
        if(!ioerr)dpcd0_wr1(0x102,0);
    }
    if(!trained||ioerr)return -10;
    edp_black();post();plane();if(ioerr||edp_postplane("memory")||!home51())return -11;
    wr(0x124,rd(0x124),"DENTIST");wr(0x36b8,0x10080001,"one stream");
    return live51()&&stable51()&&!rd(0x3a8c)&&!ioerr?1:-12;
}
int xy51_restore(void){
    if(!down)return 0;
    int rc=-20;ioerr=0;
    if(savedGfx<0)savedGfx=xy_read("debug.phx_pm_gfxoff");
    if(image&&used&&xy_safe()&&take51()&&!put51("debug.phx_pm_gfxoff",0)&&!open_kext()){
        rc=restore51();IOServiceClose(conn);conn=0;
    }
    if(rc>0){down=0;waiting=1;}else fallback51();
    trace51("restore",rc);return rc;
}
// Latch only the verified VMID0 SSE home surface. Keep OLED dark until scanout advances.
static int latch51(void){
    if(!home51()||xy_external()||!live51()||!stable51()||rd(0x3a8c)||!lock51())return -1;
    unsigned hub=rd(0x3ab3),lock=rd(0x504a),dpg=rd(0x4d14);
    if(ioerr||hub==~0u||lock==~0u||(dpg!=0x30&&dpg!=0x31&&dpg!=0))return -2;
    if(lock&1)wr(0x504a,0,"unlock");
    if(hub&5)wr(0x3ab3,hub&~5u,"unblank");
    wr(0x3ac7,2879,"pitch");wr(0x3ac9,0,"VMID0");wr(0x3acb,128,"surface hi");wr(0x3aca,0,"surface lo");
    if(!stable51())return -3;
    wr(0x3aca,0,"latch");if(!stable51()||!scan51()||rd(0x3a8c)||ioerr)return -4;
    if(dpg&1)wr(0x4d14,dpg&~1u,"release black");
    if(!stable51()||!scan51()||!lock51())return -5;
    if(rd(0x63d4)==0x30010)wr(0x63d4,0x30011,"BLON");
    return rd(0x63d4)==0x30011&&!ioerr?1:-6;
}
void xy51_reveal(void){
    if(!waiting||!xy_safe()||xy_read("debug.phxfb_bl_dark")!=0)return;
    int rc=-7;ioerr=0;
    if(take51()&&!open_kext()){
        rc=latch51();IOServiceClose(conn);conn=0;
    }
    if(rc>0){
        release51();char b[256]={0};size_t n=sizeof b-1;
        if(xy_lock(2)||sysctlbyname("debug.xingyao_oled",b,&n,NULL,0)||!strstr(b,"source_enabled=1 ")||!strstr(b," blanked=0"))rc=-8;
        else {waiting=0;resumeGfx();unlink(PENDING);unlink(BUSY);}
    }
    trace51("latch",rc);
}
void xy51_finish(void){if(waiting||down){fallback51();trace51("incomplete",-1);}}
