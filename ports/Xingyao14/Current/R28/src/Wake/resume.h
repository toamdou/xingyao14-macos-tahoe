// Wujie 8c8753e, ext-display/edp-on.sh step 9. The kernel owns all mode
// nesting and accelerator enable decisions in NVAccel::resumeDisplay().
static int resumeFrames(int initial){
    int frames=initial;
    resumePair();
    for(int i=1;i<=100;i++){
        frames=get("debug.nvaccel_iop_ok");
        if((long long)frames-initial>=2) break;
        if(i==40 && frames==initial) resumePair();
        usleep(20000);
    }
    if(frames==initial){
        resumePair();
        for(int i=0;i<30;i++){
            frames=get("debug.nvaccel_iop_ok");
            if(frames>initial) break;
            usleep(20000);
        }
    }
    return frames;
}
