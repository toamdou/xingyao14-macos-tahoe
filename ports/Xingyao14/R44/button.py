from pathlib import Path as P
import hashlib,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R44';b=d/'src/button'
shutil.copytree(root/'R28/src/button',b,dirs_exist_ok=True)
p=b/'XingyaoPowerButton.cpp';assert hashlib.sha256(p.read_bytes()).hexdigest()=='912329737cfbcc4b2643bffae1b0b5475283c2f10f44d5c6562a36715b91f3fa'
s='#include <IOKit/IOUserClient.h>\n'+p.read_text().replace('1.0.1','1.0.2').replace('    bool armed {false};','    unsigned policy {0};\n    bool armed {false};').replace('    void stop(IOService *provider) override;', '''    void stop(IOService *provider) override;
    IOReturn setProperties(OSObject *obj) override {
        if (IOUserClient::clientHasPrivilege(current_task(), kIOClientPrivilegeAdministrator)!=kIOReturnSuccess)
            return kIOReturnNotPrivileged;
        auto dict=OSDynamicCast(OSDictionary,obj);
        if (!dict || dict->getCount()!=1 || !lock || isInactive()) return kIOReturnBadArgument;
        auto num=OSDynamicCast(OSNumber,dict->getObject("XYActions"));
        if (!num || num->unsigned64BitValue()>13 || (num->unsigned32BitValue()&6)==6) return kIOReturnBadArgument;
        auto pm=getPMRootDomain(); if (!pm) return kIOReturnNotReady;
        const unsigned next=num->unsigned32BitValue();
        const unsigned old=__atomic_load_n(&policy,__ATOMIC_ACQUIRE);
        if ((next^old)&6) {
            if (pm->getProperty("AppleClamshellState")!=kOSBooleanFalse) return kIOReturnBusy;
            if ((next^old)&4) {
                auto rc=pm->receivePowerNotification((next&4)?kIOPMDisableClamshell:kIOPMEnableClamshell);
                if(rc!=kIOReturnSuccess)return rc;
            }
        }
        __atomic_store_n(&policy,next,__ATOMIC_RELEASE);
        setProperty("XYActions",next,32);
        return kIOReturnSuccess;
    }''').replace('        root->receivePowerNotification(kIOPMSleepNow);','''        if (__atomic_load_n(&self->policy,__ATOMIC_ACQUIRE)&1) {
            auto props=OSDictionary::withCapacity(1);
            if(props){
                if(props->setObject("IORequestIdle",kOSBooleanTrue)) {
                    auto rc=display->setProperties(props);
                    self->setProperty("XYIdleResult",static_cast<unsigned>(rc),32);
                }
                props->release();
            }
        } else root->receivePowerNotification(kIOPMSleepNow);''').replace('    registerService();','    setProperty("XYActions",static_cast<unsigned long long>(0),32);\n    registerService();')
p.write_text(s);p=b/'Info.plist';p.write_text(p.read_text().replace('1.0.1','1.0.2'))
sp.run(['bash',root/'R28/button.sh'],cwd=d,check=True)
