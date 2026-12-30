edit('        activeSink = selected;', '''        activeSink = selected;
        // Read the selected eDP table entry, not MAX_LINK_RATE (zero in table mode).
        auto r=registers(map); uint8_t idx=0, rate[2]={}, caps[4]={}, conf[11]={};
        if(selected.channel==0 && r.transfer(0,false,0x115,&idx,1) &&
           r.transfer(0,false,0x10+2*(idx&7),rate,2) && r.transfer(0,false,0,caps,4) &&
           r.transfer(0,false,0x100,conf,11)) {
            unsigned mbps=(rate[0]+256u*rate[1])/5;
            fb->setProperty("XY48LinkMbps",mbps,32);
            fb->setProperty("XY48TPS4",(caps[3]&128)!=0);
            fb->setProperty("XY48TPS3",(caps[2]&64)!=0);
            fb->setProperty("XY48LinkConfig",conf,sizeof(conf));
            fb->setProperty("XY48Panel",idx==3 && mbps==8100 && conf[0]==0 && (conf[1]&31)==4 && (conf[10]&1));
        }''')
edit('    const bool ready = panelaux::readSink(access, activeSink.channel, current) &&','''    const bool locked=sampled && lanes[0]==0x77 && lanes[1]==0x77 && (lanes[2]&1) && lanes[2]!=0xff;
    const bool pipe=access.words && access.count>0x63d4 && access.words[0x4fea]==3079 &&
        access.words[0x4fef]==1919 && (access.words[0x5001]&1) && (access.words[0x55cc]&1) &&
        (access.words[0x63d4]&0x10) && !(access.words[0x4d14]&1) && access.words[0x3ac9]==0;
    const bool ready = (!resuming || (locked && pipe)) && panelaux::readSink(access, activeSink.channel, current) &&''')
edit('        if (ok) auxBlanked = false;', '''        uint8_t ack[2]={};
        if (ok) ok=access.transfer(activeSink.channel,false,0x32e,ack,2) && ack[0]==1 && ack[1]==1;
        if (ok) auxBlanked = false;''')
edit('        if (attempt) IOSleep(25);','        if (attempt) IOSleep(attempt==1?10:25);')
edit('attempt<3;', 'attempt<5;')
# Serialize cold training vs. the bridge (including live brightness queries).
edit('static unsigned powerEpoch;', '''static unsigned powerEpoch;
static bool xyTraining=false;''')
edit('    auto access = registers(panelMap);\n    uint8_t power', '''    if(xyTraining){
        if(level)sliderLevel=level>sliderMax?sliderMax:level;
        IOLockUnlock(panelLock);return false;
    }
    auto access = registers(panelMap);
    uint8_t power''')
edit('int oledStatus SYSCTL_HANDLER_ARGS {', '''int xyTrainingControl SYSCTL_HANDLER_ARGS {
    int v=0;
    if(!req->newptr)return EINVAL;
    if(req->newlen!=sizeof(v) || SYSCTL_IN(req,&v,sizeof(v)) || v<0 || v>2)return EINVAL;
    IOLockLock(panelLock);
    auto fb=activeFramebuffer;
    if(!fb || !oledSleep || activeSink.channel!=0){IOLockUnlock(panelLock);return ENXIO;}
    if(v==1){xyTraining=true;auxBlanked=true;++powerEpoch;}
    if(v==0)xyTraining=false;
    bool reveal=v==2 && !xyTraining && !wantsBlank && auxBlanked;
    uint32_t level=sliderLevel;
    if(reveal)fb->retain();
    IOLockUnlock(panelLock);
    if(reveal){bool ok=setBrightness(fb,level);fb->release();return ok?0:EIO;}
    return 0;
}
SYSCTL_PROC(_debug, OID_AUTO, xy48_training, CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_LOCKED,
    0,0,xyTrainingControl,"I","Serialize SDC4203 reconstruction and retry native reveal");
int oledStatus SYSCTL_HANDLER_ARGS {''')
edit('    if (!activeFramebuffer) { IOLockUnlock(panelLock); return ENXIO; }','    if (!activeFramebuffer || xyTraining) { IOLockUnlock(panelLock); return ENXIO; }')
edit('            sysctl_register_oid(&sysctl__debug_xingyao_oled);','            sysctl_register_oid(&sysctl__debug_xy48_training);\n            sysctl_register_oid(&sysctl__debug_xingyao_oled);')
