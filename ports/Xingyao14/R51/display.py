from pathlib import Path as P
import os,subprocess as sp,re
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R51';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp);before=root/'R42/tmp';base=src.parent/'R28/src'
a=(root/'R48/tmp/link.c').read_text().split('static int xy_restore(void)')[0]
i=a.index('static int edp_suspend(void)');j=a.index('static void aux0_init(void) {',i);k=a.index('static int aux0_xfer',j)
b=a[i:j].replace('   aux0_init();\n   dpcd0_wr1(0x600, 2);','   if(dpcd0_wr1(0x600, 2))return 1;').replace('if ((s0 & 3u) == 3u)', 'if ((s0 & 3u) == 3u && rd(0x367d)==CW4_O && rd(0x367e)==FBHI && rd(INBOX1_BASE)==0x64000000)')
# Never address the BIOS-owned mailbox as if it were our CW4. After stopping
# the stream, initialize the board DMUB before asking it to disable UNIPHY.
b=b.replace('   uint32_t s0 = rd(0x036a3u);','''   uint32_t s0 = rd(0x036a3u);
   if((s0&3u)!=3u || rd(0x367d)!=CW4_O || rd(0x367e)!=FBHI || rd(INBOX1_BASE)!=0x64000000){
      if(!ioerr && !xy_firmware() && !start(HDMI "vbios.bin"))s0=rd(SCRATCH0);
      else s0=0;
   }''').replace('      edp_tx_cmd(0, 0, 0, 0);','      if(edp_tx_cmd(0,0,0,0))return 2;').replace('      cmdw(w_init);','      if(cmdw(w_init))return 3;').replace('      cmdw(w_d3);','      if(cmdw(w_d3))return 4;')
a=a[:i]+b+'''static const unsigned auxRegs[]={DDC1_MASK,DDC1_A,DDC1_EN,AUX_CTRL_5,AUX0_CONTROL,AUX0_RX_CTRL0,AUX0_RX_CTRL1,HPD0_CTRL,0x55d3};
static unsigned auxValues[9];
static void aux0_init(void){
    for(int i=0;i<7;i++)wr(auxRegs[i],auxValues[i],"AUX0 saved");
}
'''+a[k:]
a=a.replace('wr(HPD0_CTRL, 0x10fa09c4u','wr(HPD0_CTRL, auxValues[7]').replace('wr(0x55d3, 0x10102000u','wr(0x55d3, auxValues[8]').replace('if ((rd(HPD0_STS) & 2u) && (rd(0x63d5) & 0x400u) == 0) break;', 'if ((rd(HPD0_STS) & 2u) && (rd(0x63d5)&31)==31) break;')
a=a.replace('if(edp_tx_cmd(1, 0, 4u, 81000u))','if(edp_tx_cmd(1, 0, 4u, 81000u))').replace('if (!f) { perror(vbios); return 1; }','if (!f) { perror(vbios); return 1; }').replace('size_t n = fread(vb, 1, sizeof vb, f); fclose(f);','size_t n = fread(vb, 1, sizeof vb, f); fclose(f);if(n!=sizeof vb)return 1;')
a=re.sub(r'(?m)^   vbios_smu_send\((0x(?:15|12|17|09|07|08|04|06), \d+)\);',r'   if(vbios_smu_send(\1))return 1;',a)
a=a.replace('if (kr) { fprintf(stderr, "open:', 'if (kr) { if(conn){IOServiceClose(conn);conn=0;} fprintf(stderr, "open:')
a+=(src/'pipe.c').read_text();(tmp/'link.c').write_text(a)
a=(root/'R50/tmp/Wake/panel.h').read_text().replace('void xy48_save(void);int xy48_restore(void);void xy48_reveal(int);','int xy51_sleep(void);int xy51_restore(void);void xy51_reveal(void);void xy51_finish(void);').replace('if(xy48valid)xy48_save();','if(xy48valid)xy48valid=xy51_sleep();').replace('if(!slept && get(', 'if(!xy48valid && !slept && get(')
a=a[:a.index('    int cold=')]+'''    int cold=xy48valid?xy51_restore():0;
    base=get("debug.nvaccel_iop_ok");
    int end=resumeFrames(base);
    if(xy48valid){
        unsigned token=generation+1;
        if(cold>0 && lid()==0 && base>=0 && end>base)xy51_reveal();
        for(int wait=1;wait<=8;wait*=2)dispatch_after(dispatch_time(DISPATCH_TIME_NOW,wait*NSEC_PER_SEC),dispatch_get_main_queue(),^{
            if(token!=generation)return;
            if(!gpuSleeping() && lid()==0 && get("debug.phx_pm_state")==1){
                if(cold<0 && wait==1 && xy51_restore()>0)resumePair();
                if(base>=0 && get("debug.nvaccel_iop_ok")>base)xy51_reveal();
            }
            if(wait==8)xy51_finish();
        });
    }
'''+a[a.index('    os_log(OS_LOG_DEFAULT,"xywake resumeDisplay frames='):]
a=a.replace('    if(gpuSleeping() || get("debug.phx_pm_state")!=1 || get("debug.phx_hang_kills")!=0)return;', '''    if(gpuSleeping() || get("debug.phx_pm_state")!=1 || get("debug.phx_hang_kills")!=0){
        if(xy48valid){
            unsigned token=generation+1;
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW,2*NSEC_PER_SEC),dispatch_get_main_queue(),^{
                if(token!=generation)return;
                if(!gpuSleeping() && get("debug.phx_pm_state")==1 && xy51_restore()>0){int b=get("debug.nvaccel_iop_ok");if(b>=0 && resumeFrames(b)>b && lid()==0)xy51_reveal();}
                xy51_finish();
            });
        }
        return;
    }''').replace('    if(base<0)return;','    if(base<0 && !xy48valid)return;')
(tmp/'Wake/panel.h').write_text(a)
a=(root/'R50/tmp/xywake.c').read_text().replace('lamp(0);cancelJoin(); panelCancel();resumeExt();','lamp(0);cancelJoin(); if(xy48valid){panelWake();++generation;}else panelCancel();resumeExt();').replace('Xingyao-R49','Xingyao-R51')
(tmp/'xywake.c').write_text(a)
a=(src.parent/'R47/wake.py').read_text();exec(a[a.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',tmp/'link.c','-Wno-unused-function',"))
