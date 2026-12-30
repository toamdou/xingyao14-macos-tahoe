static int xy_home(void){return rd(0x3935)==0x8000 && rd(0x3936)==0x807f && rd(0x3937)==0x800 &&
    rd(0x397b)==0x303 && rd(0x4fea)==3079 && rd(0x4fef)==1919 && rd(0x3ac9)==0 && rd(0x3acb)==0x80 && rd(0x3aca)==0;}
static int xy_external(void){return (rd(0x5081)|rd(0x5101)|rd(0x5181))&1;}
void xy48_save(void){
    free(image);image=NULL;used=0;
    if(!xy_safe() || open_kext())return;
    if(xy_home() && !xy_external() && rd(0x141)==709633000 && rd(0x142)==600000000 && rd(0x55cb)==3 &&
       rd(0x560f)==0xb400708 && rd(0x55c9)==0x02000000 && rd(0x5d2e)==0x03020100 && !ioerr){
        if(edp_save("memory") || ioerr || !used){free(image);image=NULL;used=0;}
    }
    IOServiceClose(conn);conn=0;
}
static int xy_restore(void){
    if(ioerr || xy_external() || ioerr)return -1;
    if(xy_home() && (rd(0x5001)&1) && (rd(0x55cc)&1) && (rd(0x63d4)&16))return 0;
    // Require positive evidence of a lost display domain. Never reprogram a retained live stream.
    if(rd(0x3935)!=0 || rd(0x397b)!=0 || (rd(0x5001)&1) || (rd(0x55cc)&1) || ioerr)return -2;
    if(xy_lock(1))return -3;
    if(edp_clks() || ioerr || xy_firmware() || start(HDMI "vbios.bin") || ioerr)return -4;
    uint64_t init[8]={0x0000000104000348ull};
    if(cmdw(init) || edp_panel_vdd_on() || ioerr)return -5;
    uint8_t caps[32]={0},oled=0;
    if(dpcd0_rd(0,caps,32) || dpcd0_rd(0x317,&oled,1) || (oled&0x11)!=0x11 ||
       (caps[2]&31)!=4 || !(caps[2]&128) || !(caps[13]&1) || (caps[22]+256*caps[23])!=40500 ||
       !(caps[2]&64 || caps[3]&128) || (caps[14]&127)>4)return -6;
    if(edp_warmup() || ioerr || !xy_safe())return -7;
    if(xy_firmware() || start(HDMI "vbios.bin") || edp_globals("memory") || edp_dccg("memory") || ioerr)return -8;
    if(rd(0x3935)!=0x8000 || rd(0x3936)!=0x807f || rd(0x3937)!=0x800 || rd(0x397b)!=0x303)return -9;
    pre();if(ioerr || edp_train() || ioerr)return -10;
    uint8_t link[3]={0};
    if(dpcd0_rd(0x202,link,3) || link[0]!=0x77 || link[1]!=0x77 || !(link[2]&1) || link[2]==255)return -11;
    edp_black();post();plane();if(ioerr || edp_postplane("memory") || ioerr || !xy_home())return -12;
    wr(0x124,rd(0x124),"DENTIST");wr(0x36b8,0x10080001,"one stream");
    uint32_t start_frame=rd(0x500c);usleep(30000);
    if(rd(0x500c)==start_frame || rd(0x3a8c)!=0 || ioerr)return -13;
    return 1;
}
int xy48_restore(void){
    if(!image || !used || !xy_safe())return 0;
    ioerr=0;if(open_kext())return -1;
    int rc=xy_restore();if(rc<0)xy_lock(0);
    IOServiceClose(conn);conn=0;syslog(LOG_NOTICE,"XY48 SDC4203 pipe recovery %d",rc);return rc;
}
void xy48_reveal(int fresh){
    ioerr=0;
    if(fresh && xy_safe() && !open_kext()){
        if(xy_home() && rd(0x4d14)==0x31 && rd(0x3a8c)==0 && !ioerr){
            wr(0x4d14,0x30,"DPG off");usleep(22000);
            if(rd(0x63d4)==0x30010 && !ioerr)wr(0x63d4,0x30011,"BLON");
        }
        IOServiceClose(conn);conn=0;
    }
    xy_lock(0);if(fresh && !ioerr && xy_safe() && xy_read("debug.phxfb_bl_dark")==0)xy_lock(2);
}
