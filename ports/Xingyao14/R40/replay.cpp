#include <cassert>
#include <cstdint>
struct Queue{bool ready;}gq[2];
using AbsoluteTime=uint64_t;using IOReturn=int;
int gpuLock=1,resumeEvent,scenario;bool resumeFailed,suspended,draining;uint64_t now;
constexpr int kMillisecondScale=1,THREAD_UNINT=0,kIOReturnTimeout=1,kIOReturnNotReady=2;
void clock_interval_to_deadline(int t,int,uint64_t *v){*v=now+t;}
uint64_t mach_absolute_time(){return now;}
void IOLockUnlock(int){--gpuLock;}
void IOLockSleepDeadline(int,int*,uint64_t dl,int){assert(dl==5000);now+=10;if(scenario==1) resumeFailed=true;if(scenario==2)suspended=draining=false;}
int waittest(){// Use a single absolute deadline even across spurious wakeups.
            uint64_t dl;
            clock_interval_to_deadline(5000, kMillisecondScale, &dl);
            while (suspended || draining) {
                if (resumeFailed || mach_absolute_time() >= dl) {
                    const IOReturn err = resumeFailed ? kIOReturnNotReady : kIOReturnTimeout;
                    IOLockUnlock(gpuLock);
                    return err;
                }
                IOLockSleepDeadline(gpuLock, &resumeEvent, *reinterpret_cast<AbsoluteTime *>(&dl), THREAD_UNINT);
            }
            return 0;}
int main(){for(int wf=0;wf<256;++wf)for(int fenceMask=0;fenceMask<4;++fenceMask)for(int q=0;q<4;++q){gq[0].ready=q&1;gq[1].ready=q&2;const int required = gq[0].ready ? 3 : 1;
                const bool alive = ((wf & 0x0Cu) == 0x0Cu) && gq[1].ready && (fenceMask & required) == required;
                assert(alive==((wf&12)==12 && (q&2) && (fenceMask&1) && (!(q&1)||(fenceMask&2))));}
for(scenario=0;scenario<3;++scenario){now=0;gpuLock=1;suspended=true;resumeFailed=false;assert(waittest()==(scenario==0?1:scenario==1?2:0));assert(gpuLock==(scenario==2));assert(now==(scenario?10:5000));}}