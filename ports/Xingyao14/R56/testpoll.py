from pathlib import Path as P
import os,subprocess as sp
s=P(__file__).resolve().parent;d=s.parents[3]/'R56';t=d/'tmp';os.environ['TMPDIR']=str(t)
a=(d/'bringup/PhxBringup.cpp').read_text();f=a[a.index('uint32_t PhxBringup::smuPoll() const {'):a.index('// One SMU 13.0.4 mailbox transaction')]
f=f.replace('PhxBringup::smuPoll() const','smuPoll()')
(t/'poll.cpp').write_text('''#include <stdint.h>
#include <assert.h>
struct {int xySmuTimeouts;} gPm;
int us,deadline,waking;
#define PHX_SMU_RESP_REG 0
int rreg(int){return us>=deadline;}
void IODelay(int n){us+=n;}
int xyElapsed(){return waking?us/1000:-1;}
'''+f+'''
int main(){deadline=3000000;assert(!smuPoll() && us==2000000);us=0;waking=1;
for(int i=0;i<12;i++)assert(!smuPoll());assert(us>=250000 && us<251000 && gPm.xySmuTimeouts==12);
deadline=us;assert(smuPoll());us=0;deadline=400;assert(smuPoll() && us==400);}
''');sp.run(['clang++',t/'poll.cpp','-o',t/'poll'],check=True);sp.run([t/'poll'],check=True);print('boot, delayed, unanswered, late response OK')
