from pathlib import Path as P
import hashlib,subprocess as sp,shutil,os
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R41';idle=out/'idle';base=root/'R32/idle';os.environ['TMPDIR']=str(out/'tmp')
assert hashlib.sha256((base/'PhxS0ix.cpp').read_bytes()).hexdigest()=='f98e847f396ad0845b8f04dc7327a5538ae22bfcba0c4bda95e66b15656cd453'
shutil.copytree(base,idle,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'));shutil.copy(src/'input.h',idle)
p=idle/'PhxS0ix.cpp';s=p.read_text()
def edit(a,b):
 global s
 if s.count(a)!=1:raise ValueError(a)
 s=s.replace(a,b)
edit('static uint32_t gGpio0Quiesce', '''#include "input.h"
static uint32_t xyIrq1=~0u,xyBefore=~0u,xyArmed8=~0u,xyAfter=~0u,xyRestored=~0u;
static unsigned xyRapid=0;
static int xyPad=0,xyMask=-1,xyDsmRc=-1,xyMaskLength=-1,xyDecision=-1;
static uint32_t gGpio0Quiesce''')
edit('        gIrq7Quiesce   = ioapicRead', '        xyIrq1 = ioapicRead(0x12u); // IRQ1 low redirection word, BSP quiesced only\n        gIrq7Quiesce   = ioapicRead')
edit('                uint32_t v = sav | (1u << 11) | (1u << 12) | (1u << 13) | (1u << 28) | (1u << 29);','                uint32_t v = (sav & ~xy41::status) | (1u << 11) | (1u << 12) | (1u << 13);')
edit('savP2 | 0x30000000u','savP2 & ~xy41::status')
edit('        __atomic_store_n(&gWake[0].flag, kWakeWaiting, __ATOMIC_RELEASE);\n        lcpu->state', '''        bool added8=false;
        xyBefore=xyArmed8=xyAfter=xyRestored=~0u;
        xyDecision=0;
        if (gFchGpioReg && armedP1 && p1==0 && p2==-1 && gGpioWake==1) {
            xyBefore=gFchGpioReg[8];
            if (xyPad==1 && gOsHint==1 && xyRapid<2) {
                xyDecision=1;
                if (xy41::eligible(xyBefore)) {
                    gFchGpioReg[8]=xy41::enable(xyBefore);
                    added8=true;
                    xyDecision=2;
                }
            }
            xyArmed8=gFchGpioReg[8];
        }
        __atomic_store_n(&gWake[0].flag, kWakeWaiting, __ATOMIC_RELEASE);
        lcpu->state''')
edit('            // Preserve pending W1C indications', '''            xyAfter=gFchGpioReg[8];
            if (added8 && xyAfter!=~0u) {
                gFchGpioReg[8]=xy41::restore(xyAfter);
                xyRestored=gFchGpioReg[8];
                const bool only8=gWakePinCount==1 && gWakePinIdx[0]==8;
                const bool quick=gTscPerMs && (readTsc()-t0)<2000ull*gTscPerMs;
                xyRapid=xy41::streak(xyRapid,quick?0u:2000u,only8);
                if (xyRestored & xy41::wake) xyRapid=2;
            } else if(added8) xyRapid=2;
            // Preserve pending W1C indications''')
edit('static int xyStep=-1;', '''static int xyStep=-1;
SYSCTL_INT(_debug, OID_AUTO, xy41_pad, CTLFLAG_RW | CTLFLAG_LOCKED, &xyPad, 0, "HPT verified TPDD wake only");''')
edit('    &sysctl__debug_xy24_usb,','    &sysctl__debug_xy41_pad, &sysctl__debug_xy24_usb,')
edit('    bool ok=args[0] && args[1] && args[2] && args[3] &&\n        ec->evaluateObject("\\\\_SB.PEP._DSM",&out,args,4)==kIOReturnSuccess;', '''    const IOReturn rc=args[0] && args[1] && args[2] && args[3] ?
        ec->evaluateObject("\\\\_SB.PEP._DSM",&out,args,4) : kIOReturnNoMemory;
    bool ok=rc==kIOReturnSuccess;
    if(!fn) xyDsmRc=static_cast<int>(rc);''')
edit('        ok=ok && p && p[0]==0xf9 && p[1]==1;', '''        xyMaskLength=mask?static_cast<int>(mask->getLength()):-1;
        xyMask=p?(p[0]|(p[1]<<8)):-1;
        ok=ok && p && p[0]==0xf9 && p[1]==1;''')
edit('            xyStep=0;', '            xyMaskLength=xyMask=xyDsmRc=-1;\n            xyStep=0;')
edit('drained=%u(0x%02x)",','drained=%u(0x%02x) irq1_q=%08x pad=%d rapid=%u pin8=%08x/%08x/%08x/%08x dsm0=%08x len=%d mask=%x",')
edit('gEcStsQuiesce, gEcDrainedCnt, gEcLastCode);','gEcStsQuiesce, gEcDrainedCnt, gEcLastCode, xyIrq1,xyDecision,xyRapid,xyBefore,xyArmed8,xyAfter,xyRestored,xyDsmRc,xyMaskLength,xyMask);')
edit('static char xyUsb[128]', 'static char xyTime[192]="unseen";\nstatic char xyUsb[128]')
edit('SYSCTL_PROC(_debug, OID_AUTO, xy24_usb,', 'SYSCTL_PROC(_debug, OID_AUTO, xy41_time, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED, xyTime, 0, statSysctl, "A", "P916F residency in microseconds");\nSYSCTL_PROC(_debug, OID_AUTO, xy24_usb,')
edit('    &sysctl__debug_xy41_pad,','    &sysctl__debug_xy41_time, &sysctl__debug_xy41_pad,')
edit('    gSt.sleepCount++;','    gSt.sleepCount++;\n    snprintf(xyTime,sizeof(xyTime),"cycle=%d unavailable",gSt.sleepCount);')
edit('    gSt.s0i3Status    =','''    snprintf(xyTime,sizeof(xyTime),"cycle=%d table=%u hint=%u sw=%llu smu=%llu fch=%llu",
        gSt.sleepCount,static_cast<unsigned>(m.table_version),static_cast<unsigned>(m.hint_count),
        (unsigned long long)m.timein_swdrips_lastcapture,(unsigned long long)m.timein_s0i3_lastcapture,
        (unsigned long long)gSt.fchS0i3Us64);
    gSt.s0i3Status    =''')
edit('        (void)pmcSendCmd(0u, nullptr, kSmuMsgLogDump, false);','        const int dumpRc=pmcSendCmd(0u, nullptr, kSmuMsgLogDump, false);\n        gSt.fchS0i3Us64=0;')
edit('        pmcReadMetrics();','        if (!dumpRc && !rc) pmcReadMetrics();')
p.write_text(s);p=idle/'Info.plist';p.write_text(p.read_text().replace('22.8.0','22.9.0'))
sp.run(['sh',idle/'build.sh',root/'MacKernelSDK'],check=True)
k=idle/'build/PhxS0ix.kext';exe=k/'Contents/MacOS/PhxS0ix';sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
def imports(path):return set(sp.check_output(['nm','-ju',path],text=True).splitlines())
extra=imports(exe)-imports(base/exe.relative_to(idle));assert not extra,extra
print(sp.check_output(['dwarfdump','--uuid',exe],text=True))
