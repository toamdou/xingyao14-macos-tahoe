#include <IOKit/IOUserClient.h>
#include <IOKit/IOLib.h>
#include <IOKit/pwr_mgt/RootDomain.h>
#include <kern/clock.h>
#include <kern/thread_call.h>
#include "VoodooGPIO.hpp"
#include "Policy.hpp"

class XingyaoPowerButton final : public IOService {
    OSDeclareDefaultStructors(XingyaoPowerButton)
    enum { pin = 0 };
    VoodooGPIO *gpio {nullptr};
    IOSimpleLock *lock {nullptr};
    thread_call_t request {nullptr};
    uint64_t blockedUntil {0};
    uint64_t debounce {0};
    uint64_t wakeGrace {0};
    unsigned policy {0};
    bool armed {false};
    bool registered {false};
    static bool boardMatches(IOService *provider);
    static void interrupt(OSObject *owner, void *, IOService *, int source);
    static void handlePress(thread_call_param_t, thread_call_param_t);
    void detachInterrupt();
public:
    bool start(IOService *provider) override;
    void stop(IOService *provider) override;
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
    }
    void free() override;
    IOReturn setPowerState(unsigned long state, IOService *) override;
};
OSDefineMetaClassAndStructors(XingyaoPowerButton, IOService)

bool XingyaoPowerButton::boardMatches(IOService *provider) {
    uint32_t eax, ebx, ecx, edx;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(0), "c"(0));
    if (ebx != 0x68747541 || edx != 0x69746e65 || ecx != 0x444d4163) return false;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(1), "c"(0));
    if (eax != 0x00a70f52 ) return false;
    auto touchpad = provider->getProvider();
    const auto address = touchpad ? OSDynamicCast(OSNumber, touchpad->getProperty("i2cAddress")) : nullptr;
    const auto mode = touchpad ? OSDynamicCast(OSString, touchpad->getProperty("Interrupt Mode")) : nullptr;
    if (!address || address->unsigned32BitValue() != 0x2c || !mode || !mode->isEqualTo("GPIO"))
        return false;
    auto matching = IOService::nameMatching("ACPI0011");
    if (!matching) return false;
    const auto button = IOService::copyMatchingService(matching);
    matching->release();
    if (!button) return false;
    const bool present = button->metaCast("IOACPIPlatformDevice") &&
        button->getName(gIOACPIPlane) && strcmp(button->getName(gIOACPIPlane), "BTNS") == 0;
    button->release();
    if (!present) return false;
    // The separate thermal ACPI device is installed only on this P916F board.
    matching = IOService::nameMatching("XNG0001");
    if (!matching) return false;
    auto board = IOService::copyMatchingService(matching);
    matching->release();
    if (!board) return false;
    board->release();
    return true;
}

void XingyaoPowerButton::handlePress(thread_call_param_t owner, thread_call_param_t) {
    auto self = static_cast<XingyaoPowerButton *>(owner);
    const auto flags = IOSimpleLockLockDisableInterrupt(self->lock);
    const bool enabled = self->armed;
    IOSimpleLockUnlockEnableInterrupt(self->lock, flags);
    if (!enabled) return;
    auto root = getPMRootDomain();
    if (!root) return;
    auto match = IOService::serviceMatching("IODisplayWrangler");
    if (!match) return;
    auto display = IOService::copyMatchingService(match);
    match->release();
    if (!display) return;
    auto marked = [](const char *cls, const char *key) {
        auto dict = IOService::serviceMatching(cls);
        if (!dict) return false;
        auto service = IOService::copyMatchingService(dict);
        dict->release();
        if (!service) return false;
        bool value = service->getProperty(key) == kOSBooleanTrue;
        service->release();
        return value;
    };
    const bool dark = marked("PhxBacklight", "PhxDark");
    const bool blank = marked("PhxAMDFB", "XingyaoOLEDBlanked");
    const bool closed = root->getProperty("AppleClamshellState") == kOSBooleanTrue;
    const auto state = display->getPowerState();
    const auto token = IOSimpleLockLockDisableInterrupt(self->lock);
    const bool active = self->armed;
    IOSimpleLockUnlockEnableInterrupt(self->lock, token);
    const auto action = xyPress(active, closed, state, dark, blank);
    if (action == XYPress::Display) {
        self->setProperty("XYDisplayPress", mach_absolute_time(), 64);
        display->activityTickle(0, 0);
        IOLog("XYButton: display activity state=%u dark=%d blank=%d\n", state, dark, blank);
    } else if (action == XYPress::Sleep) {
        if (__atomic_load_n(&self->policy,__ATOMIC_ACQUIRE)&1) {
            auto props=OSDictionary::withCapacity(1);
            if(props){
                if(props->setObject("IORequestIdle",kOSBooleanTrue)) {
                    auto rc=display->setProperties(props);
                    self->setProperty("XYIdleResult",static_cast<unsigned>(rc),32);
                }
                props->release();
            }
        } else root->receivePowerNotification(kIOPMSleepNow);
    }
    display->release();
}

void XingyaoPowerButton::interrupt(OSObject *owner, void *, IOService *, int source) {
    if (source != pin) return;
    auto self = static_cast<XingyaoPowerButton *>(owner);
    const auto flags = IOSimpleLockLockDisableInterrupt(self->lock);
    const auto now = mach_absolute_time();
    if (self->armed && self->request && now >= self->blockedUntil) {
        self->blockedUntil = now + self->debounce;
        thread_call_enter(self->request);
    }
    IOSimpleLockUnlockEnableInterrupt(self->lock, flags);
}

bool XingyaoPowerButton::start(IOService *provider) {
    if (!boardMatches(provider) || !IOService::start(provider)) return false;
    auto matching = IOService::serviceMatching("VoodooGPIOAMD");
    if (!matching) return false;
    auto controller = IOService::copyMatchingService(matching);
    matching->release();
    if (!controller) return false;
    gpio = static_cast<VoodooGPIO *>(controller->metaCast("VoodooGPIO"));
    if (!gpio) {
        controller->release();
        return false;
    }
    const auto name = OSDynamicCast(OSString, gpio->getProperty("IONameMatched"));
    if (!name || !name->isEqualTo("AMDI0030")) return false;
    lock = IOSimpleLockAlloc();
    if (!lock) return false;
    request = thread_call_allocate(handlePress, this);
    if (!request) return false;
    clock_interval_to_absolutetime_interval(500, kMillisecondScale, &debounce);
    clock_interval_to_absolutetime_interval(2000, kMillisecondScale, &wakeGrace);
    if (gpio->registerInterrupt(pin, this, interrupt, nullptr) != kIOReturnSuccess) {
        detachInterrupt();
        return false;
    }
    registered = true;
    // BTNS._CRS exposes pin 0 with a pull-up. A falling edge is a press.
    if (gpio->setInterruptTypeForPin(pin, IRQ_TYPE_EDGE_FALLING) != kIOReturnSuccess ||
        gpio->enableInterrupt(pin) != kIOReturnSuccess) {
        detachInterrupt();
        return false;
    }
    static IOPMPowerState states[] = {
        {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
        {1, kIOPMPowerOn, kIOPMPowerOn, kIOPMPowerOn, 0, 0, 0, 0, 0, 0, 0, 0},
    };
    PMinit();
    provider->joinPMtree(this);
    registerPowerDriver(this, states, ARRAY_SIZE(states));
    setPowerState(1, this);
    setProperty("XYActions",static_cast<unsigned long long>(0),32);
    registerService();
    return true;
}

IOReturn XingyaoPowerButton::setPowerState(unsigned long state, IOService *) {
    const auto flags = IOSimpleLockLockDisableInterrupt(lock);
    armed = state != 0;
    blockedUntil = mach_absolute_time() + wakeGrace;
    IOSimpleLockUnlockEnableInterrupt(lock, flags);
    return IOPMAckImplied;
}

void XingyaoPowerButton::detachInterrupt() {
    const auto flags = IOSimpleLockLockDisableInterrupt(lock);
    armed = false;
    auto active = request;
    request = nullptr;
    IOSimpleLockUnlockEnableInterrupt(lock, flags);
    // Unregister masks only this pin. Do not disable the IOAPIC line
    // shared with the touchpad's GPIO interrupt.
    if (registered) { gpio->unregisterInterrupt(pin); registered = false; }
    if (active) {
        thread_call_cancel_wait(active);
        thread_call_free(active);
    }
}

void XingyaoPowerButton::stop(IOService *provider) {
    PMstop();
    detachInterrupt();
    IOService::stop(provider);
}

void XingyaoPowerButton::free() {
    if (gpio) gpio->release();
    if (lock) IOSimpleLockFree(lock);
    IOService::free();
}

extern "C" {
kern_return_t _start(kmod_info_t *, void *) { return KERN_SUCCESS; }
kern_return_t _stop(kmod_info_t *, void *) { return KERN_FAILURE; }
KMOD_EXPLICIT_DECL(local.xingyao.PowerButton, "1.0.2", _start, _stop)
__private_extern__ kmod_start_func_t *_realmain = _start;
__private_extern__ kmod_stop_func_t *_antimain = _stop;
__private_extern__ int _kext_apple_cc = __APPLE_CC__;
}
