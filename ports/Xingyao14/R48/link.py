from pathlib import Path as P
import os,subprocess as sp,re
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R48';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
up=root/'R27/Wujie/scripts/macos/ext-display';assert sp.check_output(['git','-C',up,'rev-parse','HEAD'],text=True).strip().startswith('ecebbb55')
live={int(l.split(':')[0],16):int(l.split()[1],16) for l in (tmp/'live').read_text().splitlines()};assert len(live)==201 and 0xffffffff not in live.values()
assert all(live[k]==v for k,v in {0x3935:0x8000,0x3936:0x807f,0x3937:0x800,0x3ac9:0,0x3acb:128,0x3aca:0,0x4fea:3079,0x4fef:1919,0x141:709633000,0x55d1:32768,0x55d2:0x701f,0x560f:0xb400708}.items())
a=(up/'dmubboot.c').read_text().split('int main(int argc')[0]
a=a.replace('#define UC_TYPE',(src/'cold.c').read_text()+'\nstatic int ioerr;\n#define UC_TYPE').replace('IOConnectCallMethod(conn, SEL_READREGS, in, 3, NULL, 0, NULL, NULL, &v, &sz);','if(IOConnectCallMethod(conn, SEL_READREGS, in, 3, NULL, 0, NULL, NULL, &v, &sz) || sz!=4)ioerr=1;').replace('if (!quiet) say','if(ioerr)return; if (!quiet) say').replace('{ n = 1; IOConnectCallScalarMethod(conn, SEL_DBG_WRITE_REG, in, 2, out, &n); }','ioerr=1;').replace('IOConnectCallScalarMethod(conn, SEL_DBG_VRAM_WRITE, in, 2, NULL, NULL);','if(!ioerr && IOConnectCallScalarMethod(conn, SEL_DBG_VRAM_WRITE, in, 2, NULL, NULL))ioerr=1;')
a=a.replace('FILE *f = fopen(path, "w");','FILE *f = open_memstream(&image,&used);').replace('fsync(fileno(f));','if(ferror(f))ioerr=1;').replace('chmod(path, 0644);','').replace('fopen(path, "r")','fmemopen(image,used,"r")').replace('if (f) {\n         char line[256];','if(!f)return 1; if (f) {\n         char line[256];')
a=a.replace('   // 1. Ensure HUBP0','   if(loaded!=NUM_EDP_GLOBAL_REGS || !have_hubbub || !have_arb)return 1;\n   // 1. Ensure HUBP0').replace('   for (int i = 0; i < NUM_EDP_DCCG_REGS; i++) {\n      if (dvalid','   if(have_dccg!=NUM_EDP_DCCG_REGS)return 1;\n   for (int i = 0; i < NUM_EDP_DCCG_REGS; i++) {\n      if (dvalid')
a=a.replace('vbios_smu_send(0x09, 540);','vbios_smu_send(0x09, 810);').replace('i < 50000;','i < 2000;')
i=a.index('static int edp_warmup');j=a.index('static int edp_pwm_init');b=a[i:j].replace('54000','81000').replace('27000','40500').replace('5.40','8.10').replace('   edp_tx_cmd(1, 0, 4u, 81000u);','   if(edp_tx_cmd(1, 0, 4u, 81000u))return 1;').replace('   say("edp DPCD','   int tps4=caps[3]&128; if(rate_idx!=3 || !assr || (caps[2]&31)!=4 || !(tps3||tps4))return 1;\n   say("edp DPCD').replace('tps3 ? 2u : 1u','tps4 ? 3u : 2u').replace('tps3 ? 0x23 : 0x22','tps4 ? 0x07 : 0x23').replace('l++) edp_tx_cmd(11, (unsigned)(vs | pe << 3), (unsigned)lanes, sym_10khz);','l++) if(edp_tx_cmd(11, (unsigned)(vs | pe << 3), (unsigned)lanes, sym_10khz))return 1;')
b=re.sub(r'(?m)^( +)(?:if \(assr\) )?dpcd0_wr1\(([^;]+)\);',r'\1if(dpcd0_wr1(\2))return 1;',b);a=a[:i]+b+a[j:]
a=a.replace('0x0b400708u, "DPG0_DPG_DIMENSIONS"','0x0f000870u, "DPG0_DPG_DIMENSIONS"').replace('if (i == 200) { quiet = 0;', 'if (i == 200) { wr(AUX0_ARB_CONTROL,0x20004,"");quiet = 0;')
a=a.replace('wr(AUX0_ARB_CONTROL,0x20004,"");quiet = 0; say("aux(port','quiet = 0; say("aux(port')
# Preserve required write strobes. All static timing, color and DLG values come from the machine.
for stage in ['pre','post','plane']:
 a+=f'\nstatic void {stage}(void){{\n'
 for row in (up/f'plan_edp_{stage}.txt').read_text().splitlines():
  if row.startswith('s '):a+=f'usleep({int(row.split()[1])*1000});\n';continue
  if not row.startswith('w '):continue
  _,r,v,*name=row.split();reg=int(r,16);value=live[reg];template=int(v,16)
  if reg in (0x55d8,0x55c8,0x5001,0x5551,0x55d0,0x55cd,0x55cc,0x504a,0x4d14,0x9580):value=template
  if reg==0x39ed:value=(value&0x7fffffff)|(template&0x80000000)
  if reg==0x3ab3:value=(value&~1)|(template&1)
  if reg==0x9100:value=0 # leave LUT bypassed until the native gamma upload
  if reg in (0x4ff0,0x4ff1):value=1919
  a+=f'wr(0x{r},0x{value:x},"{name[0]}");\n'
 a+='}\n'
a+=(src/'recover.c').read_text().replace('free(image);','ioerr=0;free(image);',1)
(tmp/'link.c').write_text(a)
base=src.parent/'R28/src';before=root/'R42/tmp';(tmp/'Wake').mkdir(exist_ok=True)
a=(root/'R47/tmp/Wake/panel.h').read_text().replace('static int panelPending','void xy48_save(void);int xy48_restore(void);void xy48_reveal(int);\nstatic int xy48valid;\nstatic int panelPending').replace('    panelPending=enabled;', '''    xy48valid=enabled && flag("PhxAMDFB",CFSTR("XY48Panel"))==1 && get("debug.phx_pm_dcn_s0i3")==127;
    if(xy48valid)xy48_save();
    panelPending=enabled;''').replace('    int end=resumeFrames(base);','''    int cold=xy48valid?xy48_restore():0;
    base=get("debug.nvaccel_iop_ok");
    int end=resumeFrames(base);
    if(cold==1){
        int fresh=base>=0 && end>base;
        xy48_reveal(fresh);
        if(!fresh && base>=0){
            unsigned token=generation+1;
            for(int i=1;i<=8;i*=2)dispatch_after(dispatch_time(DISPATCH_TIME_NOW,i*NSEC_PER_SEC),dispatch_get_main_queue(),^{
                if(token!=generation || gpuSleeping() || lid()!=0 || get("debug.phxfb_bl_dark")!=0)return;
                if(get("debug.nvaccel_iop_ok")>base)xy48_reveal(1);
            });
        }
    }''')
(tmp/'Wake/panel.h').write_text(a);(tmp/'xywake.c').write_text((root/'R47/tmp/xywake.c').read_text())
a=(src.parent/'R47/wake.py').read_text();exec(a[a.index("sp.run(['clang'"):].replace("tmp/'xywake.c',","tmp/'xywake.c',tmp/'link.c','-Wno-unused-function',"))
