#include <IOKit/IOLib.h>
#include <IOKit/IOMessage.h>
#include <IOKit/pci/IOPCIDevice.h>
#include <IOKit/acpi/IOACPIPlatformDevice.h>
#include <pexpert/pexpert.h>
#include "Phoenix.hpp"

class OpenUSB4AMD : public IOService {
    OSDeclareDefaultStructors(OpenUSB4AMD)
    IOLock *lock = nullptr;
    IOPCIDevice *pci = nullptr;
    static const USB4PlatformEntry *identify(IOPCIDevice *p) {
        if (!p || p->isInactive()) return nullptr;
        return phoenix::match(p->configRead32(0),p->configRead32(0x2c),p->configRead32(8)>>8,
                              p->getDeviceNumber(),p->getFunctionNumber());
    }
    void invalidate(const char *state) {
        setProperty("AMDState",state);
        for (auto key : keys) removeProperty(key);
    }
    static constexpr const char *keys[] = {"AMDCaps","AMDVersion","AMDHops","AMDTx0Enabled",
        "AMDRx0Enabled","AMDPMCSR","AMDCommand","AMDBAR0Length"};
    void refresh() {
        invalidate("checking");
        if (!identify(pci)) return invalidate("unavailable");
        UInt8 off=0;
        pci->findPCICapability(kIOPCIPowerManagementCapability,&off);
        if (off<0x40 || off>0xf8 || (off&3)) return invalidate("pm-unavailable");
        auto pm=pci->configRead16(off+4), cmd=pci->configRead16(4);
        auto mem=pci->getDeviceMemoryWithRegister(kIOPCIConfigBaseAddress0);
        uint64_t len=mem ? mem->getLength() : 0;
        setProperty("AMDPMCSR",pm,16);
        setProperty("AMDCommand",cmd,16);
        setProperty("AMDBAR0Length",len,64);
        if (auto reason=phoenix::blocked(pm,cmd,len)) {setProperty("AMDState",reason);return;}
        auto map=pci->mapDeviceMemoryWithRegister(kIOPCIConfigBaseAddress0,kIOMapReadOnly|kIOMapInhibitCache);
        if (!map) {setProperty("AMDState","map-failed");return;}
        auto base=map->getVirtualAddress();
        if (!base || !identify(pci) || phoenix::blocked(pci->configRead16(off+4),pci->configRead16(4),map->getLength())) {
            map->release();return invalidate("state-changed");
        }
        auto read=[base](unsigned offset){return *reinterpret_cast<volatile const UInt32 *>(base+offset);};
        auto cap=read(NHI_REG_HOP_COUNT);
        setProperty("AMDCaps",cap,32);
        if (phoenix::valid(cap)) {
            auto tx=read(NHI_REG_TX_OPTIONS_BASE), rx=read(NHI_REG_RX_OPTIONS_BASE);
            if (tx!=~0u && rx!=~0u && read(NHI_REG_HOP_COUNT)==cap) {
                setProperty("AMDVersion",phoenix::version(cap),8);
                setProperty("AMDHops",phoenix::hops(cap),32);
                setProperty("AMDTx0Enabled",bool(tx & NHI_RING_FLAG_ENABLE));
                setProperty("AMDRx0Enabled",bool(rx & NHI_RING_FLAG_ENABLE));
                setProperty("AMDState","capabilities-read");
            } else invalidate("unstable-MMIO");
        } else setProperty("AMDState","invalid-caps");
        map->release();
    }
public:
    IOService *probe(IOService *p,SInt32 *score) override {
        int off=0;
        if (PE_parse_boot_argn("-openusb4_off",&off,sizeof(off)) || !identify(OSDynamicCast(IOPCIDevice,p))) return nullptr;
        return IOService::probe(p,score);
    }
    bool start(IOService *p) override {
        auto dev=OSDynamicCast(IOPCIDevice,p);
        auto plat=identify(dev);
        if (!plat || !IOService::start(p)) return false;
        lock=IOLockAlloc();
        if (!lock) { IOService::stop(p);return false; }
        setProperty("Stage1_Platform",plat->modelName);
        unsigned fn=dev->getFunctionNumber();
        setProperty("AMDFirmwarePort",fn-4,8);
        setProperty("AMDExpectedRoot",fn==5 ? "GP11@3,1" : "GP12@4,1");
        setProperty("AMDXHCI",fn==5 ? "XHC3.PRT2" : "XHC4.PRT2");
        setProperty("AMDPCIBus",dev->getBusNumber(),8);
        for (int i=0;i<8;i++) {
            int kind=0;
            if(dev->getInterruptType(i,&kind)!=kIOReturnSuccess) break;
            if(kind & kIOInterruptTypePCIMessaged) {setProperty("AMDMSIIndex",unsigned(i),32);break;}
        }
        setProperty("AMDTunnelManager",false);
        auto sb=IORegistryEntry::fromPath("IOACPIPlane:/_SB");
        auto acpi=OSDynamicCast(IOACPIPlatformDevice,sb);
        UInt32 ctrl=0;
        if (acpi && acpi->evaluateInteger("U4PC",&ctrl)==kIOReturnSuccess)
            setProperty("AMDFirmwarePolicy",ctrl,32);
        setProperty("AMDSbOsc",!acpi ? "unknown" : acpi->validateObject("_OSC")==kIOReturnSuccess ? "present" : "absent");
        OSSafeReleaseNULL(sb);
        IOLockLock(lock);
        pci=dev;
        refresh();
        IOLockUnlock(lock);
        registerService();return true;
    }
    IOReturn message(UInt32 type,IOService *p,void *arg=nullptr) override {
        bool wake=type==kIOMessageServiceIsResumed || type==kIOMessageDeviceHasPoweredOn;
        if (lock && (wake || type==kIOMessageServiceIsSuspended || type==kIOMessageDeviceWillPowerOff)) {
            IOLockLock(lock);
            if (pci && p==pci) { if (wake) refresh(); else invalidate("suspended"); }
            IOLockUnlock(lock);
        }
        return IOService::message(type,p,arg);
    }
    void stop(IOService *p) override {
        IOLockLock(lock);pci=nullptr;IOLockUnlock(lock);
        IOService::stop(p);
    }
    void free() override { if (lock) IOLockFree(lock);IOService::free(); }
};
OSDefineMetaClassAndStructors(OpenUSB4AMD, IOService)
