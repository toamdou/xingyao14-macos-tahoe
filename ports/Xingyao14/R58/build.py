from pathlib import Path as P
import os,shutil,hashlib,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R58';tmp=d/'tmp';os.environ['TMPDIR']=str(tmp);prior=root/'R56'
for n in ('bringup','amd'):shutil.copytree(prior/n,d/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
p=d/'bringup/PhxBringup.cpp';assert hashlib.sha256(p.read_bytes()).hexdigest()=='696e13d9a6af1a3a1c9b272a5d61bf19494a250d53210e04943da862e1b364d3'
shutil.copy2(src/'mailbox.hpp',p.parent)
a='#include "mailbox.hpp"\n'+p.read_text();a=a.replace('    bool smuUsed{false};','    xy58::Pending xyMailbox;\n    bool smuUsed{false};')
i=a.index('                smuUsed = true;',a.index('phxWakeTrace(0xD3u)'));j=a.index('                IOLockUnlock(smuLock);',i)
a=a[:i]+'''                uint32_t tresp=0,tout=0;
                if(xyMailbox.ready(rreg(PHX_SMU_RESP_REG))){
                    smuUsed=true;
                    wreg(PHX_SMU_RESP_REG,0);wreg(PHX_SMU_ARG_REG,0x1234u);
                    wreg(PHX_SMU_MSG_REG,PHX_PPSMC_TestMessage);
                    phxWakeTrace(0xD4u);
                    tresp=smuPoll();tout=rreg(PHX_SMU_ARG_REG);
                    if(xyElapsed()>=0)xyMailbox.sent(tresp);
                }
'''+a[j:]
a=a.replace('    if (smuUsed && smuPoll() == 0) {','''    if ((xyMailbox.waiting && !xyMailbox.ready(rreg(PHX_SMU_RESP_REG))) || (smuUsed && smuPoll() == 0)) {''').replace('    uint32_t r = smuPoll();\n    *resp = r;', '''    uint32_t r = smuPoll();
    if(xyElapsed()>=0)xyMailbox.sent(r);
    *resp = r;''')
a=a.replace('    if (pmDead || (!pmReady && !pmSetup()))','''    if(!pmDead && !pmReady && pciDeviceId==0x1900 && mmio && smuLock){
        IOLockLock(smuLock);
        if(xyMailbox.waiting && !xyMailbox.ready(rreg(PHX_SMU_RESP_REG))){
            // No busy wait or message replay. A later normal PM tick can finish DriverIf setup.
            pmDead=xyMailbox.expired();gPm.state=pmDead?-1:-5;
            IOLockUnlock(smuLock);return;
        }
        IOLockUnlock(smuLock);
    }
    if (pmDead || (!pmReady && !pmSetup()))''');assert a.count('xyMailbox.sent(')==2;p.write_text(a)
sp.run(['sh',d/'bringup/build.sh',root/'MacKernelSDK'],check=True);k=d/'bringup/build/PhxBringup.kext';sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
x=k/'Contents/MacOS/PhxBringup';imports=lambda x:set(sp.check_output(['nm','-uj',x]).split());assert not imports(x)-imports(prior/x.relative_to(d));uid=sp.check_output(['dwarfdump','--uuid',x],text=True).split()[1];print(uid)
for n in ['bringup5.sh','recover_vcn.sh','r18-power.sh']:
 a=((root/'R57' if n=='r18-power.sh' else prior)/n).read_text().replace('F1817784-7200-350D-B33E-615CC59B2406',uid);assert a.count(uid)==1
 if n=='r18-power.sh':
  a=a.replace('local mode=board sleepmode=deep hint=1','local mode=safe sleepmode=deep hint=0 d3=0 dcn=0 vcn=0').replace(' hint=0;d3=0;dcn=0;vcn=0',' # An incomplete panel transaction continues to veto full power loss.')
 p=d/n;p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
