from pathlib import Path as P
import os,shutil,subprocess as sp,hashlib
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R57';t=d/'tmp';t.mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(t)
for src in ('R56/idle','R51/usb'):shutil.copytree(r/src,d/P(src).name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=d/'idle/PhxS0ix.cpp';assert sha(p)=='61476757a707f8c7678fbbf7b4670eaff4fc7e9c8b3a19bb1d5a0ad5f62335fe'
shutil.copy2(s/'edge.hpp',p.parent)
a='#include "edge.hpp"\n'+p.read_text();a=a.replace('static char xyTime[192]', '''static char xyEdges[320]="unseen";
static uint64_t xyEntry0,xyExit0;
static int xyFan0,xyFan1,xyTemp0,xyPrevious;
static unsigned xyPending;
static char xyTime[192]''').replace('SYSCTL_PROC(_debug, OID_AUTO, xy41_time,','''SYSCTL_PROC(_debug, OID_AUTO, xy57_edges, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED, xyEdges, 0, statSysctl, "A", "HPT EC edges and SSC delta");
SYSCTL_PROC(_debug, OID_AUTO, xy41_time,''').replace('&sysctl__debug_xy41_time,','&sysctl__debug_xy57_edges, &sysctl__debug_xy41_time,')
a=a.replace('if (ecDev && gOsHint==1 && !xyArmed','''xyPrevious=gSt.sleepCount;xyFan0=xyFan1=xyTemp0=-1;
            if (ecDev && gSt.ecReady && gSt.pmcReady && gSt.cStateBase==0x413 && gCStateMode==2 && !xyArmed''').replace('                xyStep=3;', '''                xyFan0=xyField(ecDev,"FNS0",65534);xyFan1=xyField(ecDev,"FNS1",65534);
                xyTemp0=xyField(ecDev,"TEMP",125);
                xyStep=3;''')
i=a.index('        for (;;) {',a.index('        if(kbc) ioapicWrite('));j=a.index('            if (maxTicks &&',i)
a=a[:i]+'        xyPending=0;\n'+a[i:j]+"""            if(loops && !maxTicks && gSt.ecReady && gGpeMask==0x800){
                xyPending=xy57::pending(pioInw(kPortPm1Sts),pioInw(kPortPm1En),pioInl(kPortGpe0Sts),pioInl(kPortGpe0En));
                if(xyPending)break;
            }
"""+a[j:]
a=a.replace('    gSt.sleepCount++;','''    gSt.sleepCount++;
    auto read57=[this](unsigned i){return fchReg?fchReg[i]:~0u;};
    xyEntry0=xy57::stamp(read57,0x30/4);xyExit0=xy57::stamp(read57,0x38/4);
    gSt.fchS0i3Us64=0;gSt.fchS0i3Us=0;
    gSt.s0i3Status=gSt.s0i3LastUs=gSt.s0i3LastMs=gSt.swDripsLastUs=-1;
    gSt.pmcOsHintErr=0;snprintf(gLastBlockers,sizeof(gLastBlockers),"unavailable");
    snprintf(xyEdges,sizeof(xyEdges),"cycle=%d pending",gSt.sleepCount);''')
a=a.replace('        if (ecDev && xyArmed) {','''        if (wasDeepIdle && xyPrevious!=gSt.sleepCount) {
            auto read57=[this](unsigned i){return fchReg?fchReg[i]:~0u;};
            uint64_t en=xy57::stamp(read57,0x30/4),ex=xy57::stamp(read57,0x38/4);
            long long us=xy57::residency(xyEntry0,xyExit0,en,ex);
            int f0=-1,f1=-1,temp=-1;
            if(ecDev && xyArmed && xyEnter==1){
                f0=xyField(ecDev,"FNS0",65534);f1=xyField(ecDev,"FNS1",65534);temp=xyField(ecDev,"TEMP",125);
            }
            snprintf(xyEdges,sizeof(xyEdges),"cycle=%d lidClosed=%d hint=%d haltMs=%d fchUs=%lld temp=%d/%d fns0=%d/%d fns1=%d/%d pm1=%04x gpe=%08x pending=%x",
                gSt.sleepCount,xyLidClosed,gOsHint,gSt.lastHaltMs,us,xyTemp0,temp,xyFan0,f0,xyFan1,f1,gSt.pm1StsWake,gSt.gpe0StsWake,xyPending);
        }
        if (ecDev && xyArmed) {''')
i=a.index('        if (fchReg) {',a.index('void PhxS0ix::onWake()'));j=a.index('        if (!dumpRc',i)
a=a[:i]+'''        auto read57=[this](unsigned i){return fchReg?fchReg[i]:~0u;};
        long long us=xy57::residency(xyEntry0,xyExit0,xy57::stamp(read57,0x30/4),xy57::stamp(read57,0x38/4));
        if(us>=0){gSt.fchS0i3Us64=static_cast<uint64_t>(us);gSt.fchS0i3Us=static_cast<int>(us);}
'''+a[j:];assert a.count('xy57::stamp')==6 and a.count('xyFan0=xyField')==1;p.write_text(a)
p=d/'idle/Info.plist';p.write_text(p.read_text().replace('22.15.0','22.16.0'))
p=d/'usb/OpenUSB4.cpp';assert sha(p)=='1047f28e0e56a16506ea5f2a31ff351c5f62f857169b723aea7cc55c6061c8e6'
a=p.read_text().replace('#include "router.hpp"\n','');i=a.index('            int status=0;',a.index('            fXY42Idle=false;'));j=a.index('            phoenixRelease();',i);a=a[:i]+a[j:];assert a==(r/'R42/usb/OpenUSB4.cpp').read_text()
a=a.replace('            if(fXY42D3 && fPCIDevice && !fPCIDevice->isInactive()) {','''            // Do not map BAR0 until PCI power has actually returned, even if policy restore succeeds.
            if(!fPCIDevice || fPCIDevice->isInactive()){fSleeping=false;setProperty("AMDState","wake-detached");return kIOPMAckImplied;}
            if(fXY42D3) {''').replace('            if (!startPhoenix()) { phoenixRelease();', '''            UInt8 cap=0;unsigned pm=0xffffu,elapsed=0;
            if(fPCIDevice->findPCICapability(kIOPCIPowerManagementCapability,&cap) && cap>=0x40 && cap<=0xf8){
                for(;;){
                    pm=fPCIDevice->configRead16(static_cast<UInt8>(cap+4));
                    if(pm==0xffffu || !(pm&3u) || elapsed>=50 || fPCIDevice->isInactive())break;
                    IOSleep(2);elapsed+=2;
                }
            }
            setProperty("XY57WakePMCSR",pm,32);setProperty("XY57WakeWaitMs",elapsed,32);
            if(fPCIDevice->isInactive() || !xy57::memoryReady(pm,fPCIDevice->configRead16(4))){
                setProperty("AMDState","wake-no-d0-or-memory");return kIOPMAckImplied;
            }
            if (!startPhoenix()) { phoenixRelease();''');assert a.count('XY57WakePMCSR')==1;shutil.copy2(s/'edge.hpp',p.parent);p.write_text('#include "edge.hpp"\n'+a)
sp.run(['sh',d/'idle/build.sh',r/'MacKernelSDK'],check=True);sp.run(['make','-B','-j4','amd-lab'],cwd=d/'usb',check=True)
a=(r/'R56/r18-power.sh').read_text()
for rel,old in [('idle/build/PhxS0ix.kext','R56'),('usb/build/PhoenixLab/OpenUSB4.kext','R51')]:
 k=d/rel;sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
 x=P(rel)/'Contents/MacOS'/k.stem;imports=lambda f:set(sp.check_output(['nm','-uj',f]).split());assert not imports(d/x)-imports(r/old/x)
 uid=lambda f:sp.check_output(['dwarfdump','--uuid',f],text=True).split()[1];print(uid(d/x));assert uid(r/old/x) in a;a=a.replace(uid(r/old/x),uid(d/x))
i=a.index('  if [[ $dcn == 127');j=a.index('  setval phx_pm_vcn_s0i3 "$vcn"',i)
a=a[:i]+'''  # Only suppress maintenance RTC under a confirmed closed lid in the HPT profile.
  if [[ ( $mode == media || $mode == board ) && $sleepmode == deep ]];then
   setval phxs0ix_hpetfix 1
   setval phxs0ix_no_rtc_wake 2
  else
   setval phxs0ix_hpetfix 0
   setval phxs0ix_no_rtc_wake 0
  fi
  setval phxs0ix_gpe_only 0
'''+a[j:];a=a.replace('  sysctl debug.phxs0ix_rtc_blocked','''  sysctl debug.xy57_edges debug.phxs0ix_oshint debug.phxs0ix_hpet_fixes debug.phxs0ix_pmc_scr1_q debug.phxs0ix_pmc_scr4_q debug.phxs0ix_pmc_scr1_act debug.phxs0ix_pmc_scr4_act debug.phxs0ix_rtc_blocked''').replace('  { cat "$G/r20-last.txt"','''  ioreg -rc OpenUSB4 -d1 -lw0 | grep -E '\\"(AMDControllerFunction|AMDState|XY42SleepD3|XY42PolicyRestored|XY57WakePMCSR|XY57WakeWaitMs)\\" =' >> "$G/r18-wake.txt" || :
  { cat "$G/r20-last.txt"''');p=d/'r18-power.sh';p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
