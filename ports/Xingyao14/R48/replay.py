from pathlib import Path as P
import os,subprocess as sp,re
s=P(__file__).resolve().parent;tmp=s.parents[3]/'R48/tmp';os.environ['TMPDIR']=str(tmp)
a=(tmp/'link.c').read_text();live={int(l.split(':')[0],16):int(l.split()[1],16) for l in (tmp/'live').read_text().splitlines()}
b='''#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <stdlib.h>
#include <string.h>
static uint32_t r[65536];static char *image;static size_t used;static int ioerr,quiet;
#define say(...) ((void)0)
#define usleep(t) ((void)0)
static uint32_t rd(unsigned x){return r[x];}
static void wr(unsigned x,unsigned v,const char *n){assert(x!=0x63d4 && x!=0x63dc);r[x]=v;}
static int vr(unsigned x){return 0;}
'''
b+=a[a.index('struct EdpGlobalReg',a.index('static int hdmi_pclk')):a.index('static int edp_black')]+a[a.index('static void pre(void)'):a.index('static int xy_external')]
b+='int main(void){\n'+''.join(f'r[{k}]={v}u;\n' for k,v in live.items())+'''
assert(xy_home());assert(!r[0x392d]);assert(!edp_save("m"));assert(used>1024);
memset(r,0,sizeof r);assert(!xy_home());assert(!edp_globals("m"));assert(!edp_dccg("m"));
pre();post();plane();assert(!edp_postplane("m"));assert((r[0x397b]&255)==3);r[0x397b]|=0x300;
assert(xy_home());assert(r[0x504a]==0 && r[0x4d14]==0x31 && r[0x5001]==0x11201 && r[0x55cc]==0x10201);
'''+''.join(f'assert(r[{k}]=={live[k]}u);\n' for k in (0x141,0x142,0x4fea,0x4feb,0x4ff6,0x560c,0x560d,0x560e,0x560f,0x55d1,0x55d2,0x55c9,0x55ca,0x3ac7,0x3acb,0x41cf,0x41d0,0x41bb))+'''free(image);puts("snapshot/blank/restore OK");}'''
(tmp/'replay.c').write_text(b);sp.run(['clang','-O1',tmp/'replay.c','-o',tmp/'replay'],check=True);sp.run([tmp/'replay'],check=True)
# Isolated eDP source/sink transcript. No IOKit, MMIO or firmware calls.
b=b[:b.index('struct EdpGlobalReg')]+'''
static int pattern, tps,rate,fail,tries;
static int edp_panel_vdd_on(void){return 0;}
static int edp_tx_cmd(unsigned a,unsigned b,unsigned c,unsigned d){if(a)assert(c==4 && d==81000);return 0;}
static int dpcd0_rd(unsigned a,uint8_t *out,int n){memset(out,0,n);
 if(!a){out[0]=0x14;out[2]=0xc4;out[3]=tps?128:0;out[13]=1;out[22]=rate&255;out[23]=rate>>8;}
 if(a==0x202 && !fail){out[0]=out[1]=pattern==0x21?0x11:0x77;out[2]=1;}
 return 0;}
static int dpcd0_wr1(unsigned a,uint8_t v){if(a==0x115)assert(v==3);return 0;}
static int dpcd0_wr(unsigned a,uint8_t *data,int n){assert(a==0x102 && n==5);pattern=data[0];tries++;return 0;}
'''+a[a.index('static int edp_train(void)'):a.index('static int edp_pwm_init')]+'''
int main(void){rate=40500;assert(!edp_train() && pattern==0x23);tps=1;assert(!edp_train() && pattern==7);
rate=27000;tries=0;assert(edp_train() && tries==0);rate=40500;fail=1;assert(edp_train() && tries<=10);puts("rate / TPS3 / TPS4 / failed CR OK");}'''
(tmp/'mock.c').write_text(b);sp.run(['clang','-O1',tmp/'mock.c','-o',tmp/'mock'],check=True);sp.run([tmp/'mock'],check=True)
