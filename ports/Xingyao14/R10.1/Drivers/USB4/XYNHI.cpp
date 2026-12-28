// Passive hardware frontend. This driver never initiates DMA, allocates paths,
// authorizes a downstream PCIe function, or impersonates a Thunderbolt domain.
#include <IOKit/IOService.h>
#include <IOKit/IOMessage.h>
#include <IOKit/IOLib.h>
#include <IOKit/pci/IOPCIDevice.h>
#include <libkern/OSKextLib.h>
#include "NHI.hpp"
class XYNHI : public IOService {
    OSDeclareDefaultStructors(XYNHI)
    IOLock *lock;
    IOPCIDevice *device;
    unsigned generation;
    void publish(xyusb4::State state, unsigned caps=0);
    void refresh();
public:
    bool start(IOService *p) override;
    void stop(IOService *p) override;
    void free() override;
    IOReturn message(UInt32 type, IOService *provider, void *arg=nullptr) override;
};
OSDefineMetaClassAndStructors(XYNHI, IOService)
void XYNHI::publish(xyusb4::State state, unsigned caps) {
    const char *names[]={"wrong-device","suspended","pm-unavailable","not-d0","memory-disabled","bar-too-short","map-failed","bad-capabilities","capabilities-read","ready-to-map"};
    setProperty("XYState",names[state]);
    setProperty("XYCapabilitiesValid",state==xyusb4::CapsReady);
    if (state!=xyusb4::CapsReady) caps=0;
    setProperty("XYCapability",caps,32);
    setProperty("XYVersion",xyusb4::version(caps),32);
    setProperty("XYHopCount",xyusb4::hops(caps),32);
    setProperty("XYGeneration",++generation,32);
}
void XYNHI::refresh(){
    if (!device || device->isInactive()) { publish(xyusb4::Suspended);return; }
    auto id=device->configRead32(kIOPCIConfigVendorID);
    auto sub=device->configRead32(kIOPCIConfigSubSystemVendorID);
    auto cls=device->configRead32(kIOPCIConfigRevisionID)>>8;
    auto index=xyusb4::controller(id,sub,cls);
    if (index<0) {publish(xyusb4::WrongDevice);return;}
    setProperty("XYControllerIndex",(unsigned)index,32);
    setProperty("XYBus",device->getBusNumber(),8);
    setProperty("XYDevice",device->getDeviceNumber(),8);
    setProperty("XYFunction",device->getFunctionNumber(),8);
    UInt8 offset=0;
    device->findPCICapability(kIOPCIPowerManagementCapability,&offset);
    unsigned pm=offset>=0x40 && offset<=0xf8 ? device->configRead16(UInt8(offset+4))&3 : 255;
    auto cmd=device->configRead16(kIOPCIConfigCommand);
    auto mem=device->getDeviceMemoryWithRegister(kIOPCIConfigBaseAddress0);
    auto len=mem?mem->getLength():0;
    setProperty("XYDState",pm,32);
    setProperty("XYMemoryLength",len,64);
    setProperty("XYCommand",cmd,16);
    auto state=xyusb4::beforeMap(cmd,pm,len);
    if(state!=xyusb4::ReadyToMap){publish(state);return;} state=xyusb4::MappingFailed;
    auto map=device->mapDeviceMemoryWithRegister(kIOPCIConfigBaseAddress0,kIOMapReadOnly|kIOMapInhibitCache);
    if(!map){publish(state);return;}
    unsigned cap=0;
    if(map->getVirtualAddress() && map->getLength()>=xyusb4::capsOffset+4 &&
       !device->isInactive() && device->configRead16(kIOPCIConfigCommand)==cmd &&
       !(device->configRead16(UInt8(offset+4))&3)){
        cap=*reinterpret_cast<volatile const UInt32*>(map->getVirtualAddress()+xyusb4::capsOffset);
        state=xyusb4::decode(cap);
    }
    map->release();
    publish(state,cap);
}
bool XYNHI::start(IOService *p) {
    auto pci=OSDynamicCast(IOPCIDevice,p);
    if (!pci || !IOService::start(p)) return false;
    lock=IOLockAlloc();
    if (!lock) { IOService::stop(p);return false; }
    generation=0;
    IOLockLock(lock);
    device=pci;
    setProperty("XYTunnelManager",false);
    refresh();
    IOLockUnlock(lock);
    registerService();
    return true;
}
IOReturn XYNHI::message(UInt32 type,IOService *provider,void *arg){
    if (lock && (type==kIOMessageServiceIsSuspended || type==kIOMessageDeviceWillPowerOff ||
        type==kIOMessageServiceIsResumed || type==kIOMessageDeviceHasPoweredOn)){
        IOLockLock(lock);
        if(device && provider==device){
            if(type==kIOMessageServiceIsResumed || type==kIOMessageDeviceHasPoweredOn) refresh();
            else publish(xyusb4::Suspended);
        }
        IOLockUnlock(lock);
    }
    return IOService::message(type,provider,arg);
}
void XYNHI::stop(IOService *p){
    if(lock){IOLockLock(lock);device=nullptr;IOLockUnlock(lock);}
    IOService::stop(p);
}
void XYNHI::free(){
    if(lock){IOLockFree(lock);lock=nullptr;}
    IOService::free();
}
extern "C" {
kern_return_t _start(kmod_info_t *,void *){return KERN_SUCCESS;}
kern_return_t _stop(kmod_info_t *,void *){return KERN_SUCCESS;}
KMOD_EXPLICIT_DECL(local.xingyao.XYNHI,"0.2.0",_start,_stop)
__private_extern__ kmod_start_func_t *_realmain=_start;
__private_extern__ kmod_stop_func_t *_antimain=_stop;
__private_extern__ int _kext_apple_cc=__APPLE_CC__;
}

