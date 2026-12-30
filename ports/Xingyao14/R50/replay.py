from pathlib import Path as P
import subprocess as sp,os
s=P(__file__).resolve().parent;t=s.parents[3]/'R50/tmp';os.environ['TMPDIR']=str(t)
a=(t/'xywake.c').read_text();a=a[a.index('static void check('):a.index('#include "wake.h"')]
b='''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>
typedef int CFRunLoopTimerRef,IOReturn,io_service_t;
int armed=1,cycle,requested,wasClosed=1,powered,ticks,baseline,aid,closed=1,count,requests;
#define sysctlbyname(...) 1
#define syslog(...) ((void)0)
#define xyPin(...) 0
#define liveMode() 0
#define lid() closed
#define IOPMAssertionDeclareUserActivity(...) (requests++,aid=1,0)
#define IOPMAssertionRelease(x) ((void)0)
#define IOServiceGetMatchingService(...) 0
#define IORegistryEntrySetCFProperty(...) ((void)0)
#define IOObjectRelease(x) ((void)0)
#define finish() (armed=0)
int get(const char *n){return strstr(n,"sleeps")?count:0;}
'''+a+'''int main(void){for(count=1;count<=54;count++){for(int i=0;i<180;i++)check(0,NULL);assert(armed && !requests);}
count=54;closed=0;check(0,NULL);assert(armed && requests==1 && aid);
for(int i=0;i<180;i++)check(0,NULL);assert(armed && !aid && requests==1);
powered=1;ticks=0;for(int i=0;i<32;i++)check(0,NULL);assert(!armed);puts("54 maintenance cycles, single lid promotion, assertion expiry and full wake OK");}'''
(t/'mock.c').write_text(b);sp.run(['clang',t/'mock.c','-o',t/'mock'],check=True);sp.run([t/'mock'],check=True)
