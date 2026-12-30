"""Offline B85 wake candidate. No EFI, running driver or boot configuration changes."""
from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];base=root/'R36';out=root/'R40';temp=out/'tmp';temp.mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(temp)
p=base/'bringup/PhxBringup.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='b7b6b081e95e8c80cffc0fcf6ff9486a019a26386113a6edb908d1b0ff69e5d0':raise ValueError('unexpected baseline')
s=p.read_text()
def edit(a,b):
 global s
 if s.count(a)!=1:raise ValueError(a)
 s=s.replace(a,b)
edit('    volatile bool suspended{false};','    bool resumeFailed{false}; // protected by gpuLock\n    volatile bool suspended{false};')
edit('            draining = true;', '            resumeFailed = false;\n            draining = true;')
edit('        if (pci)\n            pci->setProperty("phx-gpu-sleeping", kOSBooleanFalse);','''        // A failed wake, including inaccessible MMIO, cannot release hardware queues.
        // Return errors to blocked clients until the queues are adopted again.
        if (gpuLock) {
            IOLockLock(gpuLock);
            if (suspended) {
                resumeFailed = true;
                IOLockWakeup(gpuLock, &resumeEvent, false);
            }
            IOLockUnlock(gpuLock);
        }
        if (pci)
            pci->setProperty("phx-gpu-sleeping", kOSBooleanFalse);''')
edit('        suspended = false;\n        draining = false;', '        resumeFailed = false;\n        suspended = false;\n        draining = false;')
edit('        uint8_t wf = 0x80u;', '        gPm.wakeFenceOk = 0;\n        gPm.wakeStage = -1;\n        uint8_t wf = 0x80u;')
edit('                const bool alive = ((wf & 0x0Cu) == 0x0Cu) && gq[1].ready;', '''                // gpuSubmit can route work to either adopted queue. Require actual progress on each.
                const int required = gq[0].ready ? 3 : 1;
                const bool alive = ((wf & 0x0Cu) == 0x0Cu) && gq[1].ready && (fenceMask & required) == required;''')
edit('            while (suspended || draining)\n                IOLockSleep(gpuLock, &resumeEvent, THREAD_UNINT);','''            // Use a single absolute deadline even across spurious wakeups.
            uint64_t dl;
            clock_interval_to_deadline(5000, kMillisecondScale, &dl);
            while (suspended || draining) {
                if (resumeFailed || mach_absolute_time() >= dl) {
                    const IOReturn err = resumeFailed ? kIOReturnNotReady : kIOReturnTimeout;
                    IOLockUnlock(gpuLock);
                    return err;
                }
                IOLockSleepDeadline(gpuLock, &resumeEvent, *reinterpret_cast<AbsoluteTime *>(&dl), THREAD_UNINT);
            }''')
for n in ('bringup','amd'):shutil.copytree(base/n,out/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
(out/'bringup'/p.name).write_text(s)
for n in ('bringup5.sh','r18-power.sh','recover_vcn.sh'):
 if (root/'R39'/n).read_text().count('159C29D5-A236-3076-ADA5-17262DFB9531')!=1:raise ValueError(n)
sp.run(['sh',out/'bringup/build.sh',root/'MacKernelSDK'],check=True)
k=out/'bringup/build/PhxBringup.kext';exe=k/'Contents/MacOS/PhxBringup'
sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
def imports(path):return set(sp.check_output(['nm','-ju',path],text=True).splitlines())
extra=imports(exe)-imports(base/exe.relative_to(out))
if extra:raise ValueError(extra)
uid=sp.check_output(['dwarfdump','--uuid',exe],text=True).split()[1]
for n in ('bringup5.sh','r18-power.sh','recover_vcn.sh'):
 text=(root/'R39'/n).read_text().replace('159C29D5-A236-3076-ADA5-17262DFB9531',uid)
 (out/n).write_text(text);(out/n).chmod(0o755);sp.run(['bash','-n',out/n],check=True)
print('Offline only, no new imports, three matching script candidates',uid)
