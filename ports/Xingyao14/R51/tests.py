from pathlib import Path as P
import os,subprocess as sp
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R51';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp)
def test(n,b):
 p=tmp/(n+'.cpp');p.write_text(b);sp.run(['clang++','-std=c++17','-I',s,p,'-o',tmp/n],check=True);sp.run([tmp/n],check=True)
test('router', '''#include "router.hpp"
#include <cassert>
#include <cstdio>
int main(){for(int mode=0;mode<=4;mode++){
unsigned n=0,v=0;int rc=xy51::suspendRouter([&](unsigned a,unsigned &x){if(mode==1)return false;x=a==5?0x8000000e:mode==2?0:(1u<<24)|(n++>=4&&mode==0);return true;},[&](unsigned x){v=x;return mode!=3;},[]{});
assert(mode==0?(rc>0&&v==0x80000001):rc<0);if(mode==4)assert(v==0x8000000e);if(mode==1||mode==2)assert(!v);
}puts("SLPR ACK / invalid / unavailable / write error / timeout restore OK");}''')
a=(tmp/'link.c').read_text();b=(r/'R48/tmp/replay.c').read_text();b=b[:b.index('struct EdpGlobalReg')]+a[a.index('struct EdpGlobalReg'):a.index('static int edp_black')]+a[a.index('static void pre(void)'):a.index('static int xy_external')]+b[b.index('int main(void)'):];test('snapshot',b)
b=(r/'R48/tmp/mock.c').read_text();b=b[:b.index('static int edp_train')]+'''static unsigned auxValues[9];\n'''+a[a.index('static int edp_train'):a.index('static int edp_pwm_init')]+b[b.index('int main(void)'):];test('linktest',b)
b='''#include <cassert>
#include <cstdio>
static unsigned r[65536];static int ioerr,freeze,link=1;
unsigned rd(unsigned x){if(x==0x500c&&!freeze)r[x]++;return r[x];}
void wr(unsigned x,unsigned y,const char*){r[x]=y;}
#define usleep(x) ((void)0)
int lock51(){return link;}
'''+a[a.index('static int xy_home'):a.index('void xy48_save')]+a[a.index('static int stable51'):a.index('static int lock51')]+a[a.index('static int latch51'):a.index('void xy51_reveal(void){')]+'''int main(){
'''+''.join('r[%s]=%su;\n'%tuple(l.split(': ')) for l in (r/'R48/tmp/live').read_text().splitlines())+'''
r[0x63d4]=0x30010;r[0x4d14]=0x31;r[0x3ae2]=0;assert(scan51());r[0x3ae2]=0xf0000080;assert(!scan51());r[0x3ae2]=128;r[0x3ab3]|=5;r[0x504a]=1;
for(auto reg:{0x3ac9,0x3a8c,0x3ae1,0x5081}){r[reg]=1;assert(latch51()<0&&r[0x63d4]==0x30010);r[reg]=0;}
freeze=1;assert(latch51()<0);freeze=0;link=0;assert(latch51()<0);link=1;
assert(latch51()==1 && !r[0x504a] && !(r[0x3ab3]&5) && r[0x4d14]==0x30 && r[0x63d4]==0x30011);puts("HUBP scan latch / stopped OTG / VM fault / external / link loss OK");}''';test('scan','#include <initializer_list>\n'+b)
# Exercise the R51 branch decisions with no I/O Kit or physical writes.
b='''#include <cstdint>
#include <cassert>
#include <cstdio>
#include <cstring>
unsigned regs[65536];int ioerr,tries,failures,fw,clocks,boot,external,live,home,lockok,planes;
unsigned rd(unsigned n){return regs[n];}
void wr(unsigned n,unsigned v,const char*){regs[n]=v;}
#define usleep(x) ((void)0)
#define xy_external() external
#define live51() live
#define home51() home
#define stable51() 1
#define lock51() lockok
#define edp_clks() (++clocks,0)
#define xy_firmware() (++fw,0)
#define start(x) (++boot,0)
#define cmdw(x) 0
#define edp_panel_vdd_on() 0
#define dpcd0_wr1(a,v) 0
int dpcd0_rd(int a,uint8_t *p,int){if(a)*p=0x97;else {p[2]=0xc4;p[13]=1;p[22]=52;p[23]=158;}return 0;}
#define edp_warmup() 0
#define edp_globals(x) 0
#define edp_dccg(x) 0
#define pre() ((void)0)
#define edp_train() (++tries<=failures)
#define edp_black() ((void)0)
#define post() ((void)0)
void plane(){planes++;live=home=1;}
#define edp_postplane(x) 0
'''+a[a.index('static int restore51'):a.index('int xy51_restore(void){')]+'''
int main(){regs[0x3935]=0x8000;regs[0x3936]=0x807f;regs[0x3937]=0x800;regs[0x397b]=0x303;
live=home=lockok=1;assert(restore51()==1&&!fw);external=1;assert(restore51()<0&&!fw);external=0;
live=0;regs[0x5001]=1;failures=2;assert(restore51()==1&&tries==3&&planes==1&&!regs[0x5001]);
tries=home=live=0;failures=0;assert(restore51()==1&&tries==1&&planes==2);
tries=home=live=0;failures=4;assert(restore51()==-10&&tries==3&&planes==2);
puts("retained / partial / cold / 3 attempts / failed training stays dark OK");}''';test('branches',b)
