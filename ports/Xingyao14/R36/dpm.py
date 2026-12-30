"""Build an offline B85 candidate. No EFI or running-kernel changes."""
from pathlib import Path as P
import os,subprocess as sp,shutil
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R36';d=out/'bringup';b=root/'R27/tmp/b85';u=root/'R27/Wujie/scripts/macmini';os.environ['TMPDIR']=str(out/'tmp')
d.mkdir(exist_ok=True);(out/'amd').mkdir(exist_ok=True)
for n in ['build.sh','Info.plist','kmod_info.c','PhxNativeABI.h']:shutil.copy(b/n,d/n)
for p in (root/'R27/tmp/amd').glob('*.h'):shutil.copy(p,out/'amd'/p.name)
s=(b/'PhxBringup.cpp').read_text();assert s==(u/'PhxBringup_wujie14.cpp').read_text()
assert (b/'PhxNativeABI.h').read_bytes()==(u/'PhxNativeABI_wujie14.h').read_bytes()
s=s.replace('    bool pmSetup();','''    bool pmSetup();
    void xyReadDpm();
    uint32_t xyDpmTicks{0};''')
s=s.replace('    int dpmMin, dpmMax;', '    int xyDpmReads, xyDpmResult, xyDpmLo, xyDpmHi;\n    int dpmMin, dpmMax;')
keys={'reads':'xyDpmReads','status':'xyDpmResult','lo':'xyDpmLo','hi':'xyDpmHi'}
for k,v in keys.items():
 name='xy36_dpm_'+k
 s=s.replace('PHX_PM_RO(phx_pm_state,',f'PHX_PM_RO({name}, {v}, "P916F SMU DPM table {k}");\nPHX_PM_RO(phx_pm_state,')
 s=s.replace('    &sysctl__debug_phx_pm_state,',f'    &sysctl__debug_{name},\n    &sysctl__debug_phx_pm_state,')
a=s.index('    uint32_t dpm[PHX_SMU_DPMCLOCKS_SIZE');z=s.index('    IOLog(',a)
s=s[:a]+'''    gPm.dpmMin = gPm.dpmMax = 0;
    gPm.xyDpmReads = 0;
    xyDpmTicks = 0;
    xyReadDpm();
'''+s[z:]
s=s.replace('bool PhxBringup::pmSetup() {','''// Retain the upstream range gate. Only consume the documented table 4 fields.
// Retry on the existing PM worker, before returning the mailbox to metrics polling.
void PhxBringup::xyReadDpm() {
    uint32_t dpm[PHX_SMU_DPMCLOCKS_SIZE / 4] = {};
    gPm.xyDpmReads++;
    const bool ok = pmTransfer(PHX_SMU_TABLE_DPMCLOCKS, dpm, sizeof dpm) == kIOReturnSuccess;
    const uint32_t lo = dpm[PHX_SMU_DPMCLOCKS_MINGFX_OFF / 4];
    const uint32_t hi = dpm[PHX_SMU_DPMCLOCKS_MINGFX_OFF / 4 + 1];
    gPm.xyDpmLo = static_cast<int>(lo);
    gPm.xyDpmHi = static_cast<int>(hi);
    gPm.xyDpmResult = !ok ? -1 : (lo >= 100 && lo < hi && hi <= 4000 ? 1 : -2);
    if (gPm.xyDpmResult == 1) {
        gPm.dpmMin = static_cast<int>(lo);
        gPm.dpmMax = static_cast<int>(hi);
    }
}

bool PhxBringup::pmSetup() {''')
s=s.replace('    phx_smu13_0_4_metrics m;\n    if (pmTransfer(','''    if (pciDeviceId == 0x1900 && !gPm.dpmMax && gPm.xyDpmReads < 4 &&
        gpuReady() && !isSleeping && !pmPaused && !pmStop && !suspended && !draining) {
        ++xyDpmTicks;
        if (xyDpmTicks == 4 || xyDpmTicks == 20 || xyDpmTicks == 120)
            xyReadDpm();
    }
    phx_smu13_0_4_metrics m;
    if (pmTransfer(''')
assert s.count('xyReadDpm();')==3 and s.count('if (!gpuReady() || !gPm.dpmMax)')==1
(d/'PhxBringup.cpp').write_text(s)
with (out/'tmp/kbuild.log').open('w') as f:sp.run(['bash',d/'build.sh',root/'MacKernelSDK'],check=True,stdout=f,stderr=sp.STDOUT)
k=d/'build/PhxBringup.kext';sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
def symbols(p):return set(sp.check_output(['nm','-uj',p/'Contents/MacOS/PhxBringup'],text=True).splitlines())
assert not symbols(k)-symbols(b/'build/PhxBringup.kext')
print('Built offline DPM candidate, no new imports')
