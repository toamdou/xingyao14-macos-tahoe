// SDC4203 EDID adapter for the existing Xingyao PhxAMDFB, not a GPU replacement.
#include <Headers/kern_api.hpp>
#include <Headers/plugin_start.hpp>
#include <IOKit/graphics/IOGraphicsTypes.h>
#include <libkern/c++/OSData.h>
#include <libkern/c++/OSNumber.h>
#include <mach-o/loader.h>
#include <kern/thread_call.h>
#include <kern/clock.h>
#include "ChargeControl.hpp"
#include "PanelAux.hpp"
#include "PanelRefresh.hpp"
#include "panel-edid.hpp"
#include "DamageCopy.hpp"

namespace {
using HasDDC = bool (*)(IOService *, IOIndex);
using ReadDDC = IOReturn (*)(IOService *, IOIndex, UInt32, IOSelect, IOOptionBits, UInt8 *, IOByteCount *);
using Connection = IOReturn (*)(IOService *, IOIndex, IOSelect, uintptr_t *);
using ModeInfo = IOReturn (*)(IOService *, IODisplayModeID, IODisplayModeInformation *);
using Start = bool (*)(IOService *, IOService *);
using Stop = void (*)(IOService *, IOService *);
using SetBrightness = bool (*)(IOService *, uint32_t);
using ReadBrightness = bool (*)(IOService *, uint32_t *);
using DisplayPower = void (*)(IOService *, bool);
using PowerState = IOReturn (*)(IOService *, unsigned long, IOService *);
using MeasureRefresh = void (*)(IOService *);
using AgdcAttribute = IOReturn (*)(void *, unsigned, unsigned long *, unsigned long,
                                  unsigned long *, unsigned long *, void *);
HasDDC originalHasDDC;
ReadDDC originalReadDDC;
Connection originalConnection;
ModeInfo originalModeInfo;
Start originalStart;
Stop originalStop;
SetBrightness originalSetBrightness;
ReadBrightness originalReadBrightness;
DisplayPower originalDisplayPower;
PowerState originalPowerState;
MeasureRefresh originalMeasureRefresh;
AgdcAttribute originalAgdcAttribute;
unsigned agdcTraceCount;
bool ddcReady;
bool useHiDPI;
bool probeAux;
bool applyBrightness;
bool tryHighRefresh;
bool oledSleep;
bool damageCopyRouted;
IOLock *panelLock;
IOService *activeFramebuffer;
IOMemoryMap *panelMap;
panelaux::Sink activeSink;
uint32_t reads;
uint32_t sliderLevel, requestedLevel;
using Vblank = void (*)(IOService *, thread_call_param_t);
Vblank originalVblank;
bool nativeGammaUnsupported;
IOService *blankingVblankOwner;
uint64_t vblankParkDeadline;
bool vblankParked;
extern bool wantsBlank, auxBlanked;
// These offsets are guarded by the installed PhxAccel UUID and code bytes.
constexpr size_t vblankTimerOffset = 0x278;
constexpr size_t vblankDeadlineOffset = 0x280;

void resumeVblankLocked(IOService *fb) {
    if (__atomic_load_n(&blankingVblankOwner, __ATOMIC_RELAXED) != fb) return;
    __atomic_store_n(&blankingVblankOwner, static_cast<IOService *>(nullptr), __ATOMIC_RELEASE);
    if (!vblankParked) return;
    vblankParked = false;
    auto fields = reinterpret_cast<uint8_t *>(fb);
    auto timer = *reinterpret_cast<thread_call_t *>(fields + vblankTimerOffset);
    if (timer) {
        *reinterpret_cast<uint64_t *>(fields + vblankDeadlineOffset) = 0;
        thread_call_enter(timer);
    }
}

void vblankTick(IOService *fb, thread_call_param_t arg) {
    // Keep the normal 120 Hz path free of locks.
    if (__atomic_load_n(&blankingVblankOwner, __ATOMIC_ACQUIRE) == fb) {
        IOLockLock(panelLock);
        const bool park = activeFramebuffer == fb && wantsBlank && auxBlanked &&
            __atomic_load_n(&blankingVblankOwner, __ATOMIC_RELAXED) == fb &&
            mach_absolute_time() >= vblankParkDeadline;
        if (park) vblankParked = true;
        IOLockUnlock(panelLock);
        if (park) return;
    }
    originalVblank(fb, arg);
}

bool wantsBlank, auxBlanked;
// Peak capability reported by the SDC4203 in Windows. The low end is a
// conservative lit floor, and the panel still applies its own ABL.
constexpr uint32_t sdc4203Peak = 407376;
constexpr uint32_t sdc4203Floor = 2000;
constexpr uint32_t sliderMax = 1024;

uint32_t luminanceForSlider(uint32_t level) {
    if (level > sliderMax) level = sliderMax;
    // CoreBrightness's linear-brightness values are already linear input.
    return sdc4203Floor + (sdc4203Peak - sdc4203Floor) * level / sliderMax;
}

uint32_t sliderForLuminance(uint32_t nits) {
    if (nits <= sdc4203Floor) return 0;
    if (nits >= sdc4203Peak) return sliderMax;
    return ((nits - sdc4203Floor) * sliderMax + (sdc4203Peak - sdc4203Floor) / 2) /
        (sdc4203Peak - sdc4203Floor);
}

const char *graphicsPaths[] = {"/System/Library/Extensions/IOGraphicsFamily.kext/Contents/MacOS/IOGraphicsFamily"};
const char *phxPaths[] = {"/Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel"};
KernelPatcher::KextInfo kexts[] = {
    {"com.apple.iokit.IOGraphicsFamily", graphicsPaths, arrsize(graphicsPaths), {true}, {}, KernelPatcher::KextInfo::Unloaded},
    {"com.luuumi.PhxAccel", phxPaths, arrsize(phxPaths), {true}, {}, KernelPatcher::KextInfo::Unloaded},
};

IOPCIDevice *panelGpu(IOService *fb) {
    if (!fb || !fb->metaCast("PhxAMDFB")) return nullptr;
    // Both internal and external heads have the same PCI provider.
    auto head = OSDynamicCast(OSNumber, fb->getProperty("IOFBDependentIndex"));
    if (!head || head->unsigned64BitValue() != 0) return nullptr;
    // Only the user's verified PCI 1002:1900; do not affect other framebuffers.
    for (auto p = fb->getProvider(); p; p = p->getProvider()) {
        auto pci = OSDynamicCast(IOPCIDevice, p);
        if (!pci) continue;
        auto vendor = OSDynamicCast(OSData, p->getProperty("vendor-id"));
        auto device = OSDynamicCast(OSData, p->getProperty("device-id"));
        const uint32_t v = 0x1002, d = 0x1900;
        if (vendor && device && vendor->getLength() == 4 && device->getLength() == 4 &&
            memcmp(vendor->getBytesNoCopy(), &v, 4) == 0 && memcmp(device->getBytesNoCopy(), &d, 4) == 0) return pci;
        break;
    }
    return nullptr;
}

bool target(IOService *fb) { return panelGpu(fb) != nullptr; }

void measureRefresh(IOService *fb) {
    if (auto pci = panelGpu(fb)) {
        if (auto map = pci->mapDeviceMemoryWithRegister(kIOPCIConfigBaseAddress5)) {
            const auto active = panelrefresh::try120(fb, map);
            fb->setProperty("XingyaoNative120Active", active);
            map->release();
        }
    }
    // The existing driver reads the resulting timing and updates its VBL timer.
    originalMeasureRefresh(fb);
}

panelaux::Registers registers(IOMemoryMap *map) {
    return {reinterpret_cast<volatile uint32_t *>(map->getVirtualAddress()), map->getLength() / sizeof(uint32_t)};
}

bool framebufferStart(IOService *fb, IOService *provider) {
    if (!originalStart(fb, provider)) return false;
    auto pci = panelGpu(fb);
    if (!pci) return true;
    if (nativeGammaUnsupported) {
        const char *const gammaKeys[] {"IOFBGammaWidth", "IOFBGammaCount", "DisplayGammaChannels",
                                      "DisplayGammaEntryCount", "DisplayGammaEntrySize"};
        for (auto key : gammaKeys)
            fb->removeProperty(key);
    }
    fb->setProperty("XYDDCReady", __atomic_load_n(&ddcReady, __ATOMIC_ACQUIRE));
    fb->setProperty("XYGammaFallback", nativeGammaUnsupported);
    auto map = pci->mapDeviceMemoryWithRegister(kIOPCIConfigBaseAddress5);
    if (!map) {
        SYSLOG("xypanel", "AUX probe: BAR5 could not be mapped");
        return true;
    }
    unsigned candidates = 0;
    panelaux::Sink sink {}, selected {};
    IOLockLock(panelLock);
    for (unsigned channel = 0; channel < panelaux::channelCount; ++channel) {
        if (!panelaux::readSink(registers(map), channel, sink)) continue;
        ++candidates;
        SYSLOG("xypanel", "AUX%u eDP=%02x adj=%02x caps=%02x disp=%02x mode=%02x source=%02x en=%02x level=%u",
            channel, sink.edpVersion, sink.adjustment, sink.sinkCaps, sink.displayControl, sink.mode,
            sink.sourceControl, sink.sourceEnabled, sink.milliNits);
        char key[24], value[144];
        snprintf(key, sizeof(key), "XingyaoAUX%u", channel);
        snprintf(value, sizeof(value), "eDP=%02x adj=%02x caps=%02x disp=%02x mode=%02x source=%02x en=%02x level=%u",
            sink.edpVersion, sink.adjustment, sink.sinkCaps, sink.displayControl, sink.mode,
            sink.sourceControl, sink.sourceEnabled, sink.milliNits);
        fb->setProperty(key, value);
        if (candidates == 1) selected = sink;
    }
    const bool enabled = applyBrightness && originalSetBrightness && originalStop && !activeFramebuffer &&
        candidates == 1 && panelaux::activeAmdOled(selected);
    if (candidates == 1) {
        // Native AUX reads on the uniquely identified eDP sink.
        const auto regs = registers(map);
        uint8_t psr[2] {}, link[2] {}, dsc {};
        if (regs.transfer(selected.channel, false, 0x070, psr, sizeof(psr))) {
            fb->setProperty("XingyaoPanelPSRVersion", psr[0], 8);
            fb->setProperty("XingyaoPanelPSRCapabilities", psr[1], 8);
        }
        if (regs.transfer(selected.channel, false, 0x100, link, sizeof(link))) {
            fb->setProperty("XingyaoPanelLinkBandwidthCode", link[0], 8);
            fb->setProperty("XingyaoPanelLinkLaneCount", link[1] & 0x1fu, 8);
            if (link[0] == 0) {
                uint8_t rate {};
                if (regs.transfer(selected.channel, false, 0x115, &rate, 1))
                    fb->setProperty("XingyaoPanelLinkRateTableIndex", rate & 7u, 8);
            }
        }
        if (regs.transfer(selected.channel, false, 0x160, &dsc, 1))
            fb->setProperty("XingyaoPanelDSCEnabled", (dsc & 1u) != 0);

        // DCN 3.1.4 HUBP0, segment 2. Take a stable snapshot of the
        // surface the display engine has latched, for AMD flip bring-up.
        constexpr auto surfaceConfig = panelaux::segment + 0x05e5;
        constexpr auto pitch = panelaux::segment + 0x0607;
        constexpr auto flipControl = panelaux::segment + 0x061b;
        constexpr auto inUseLow = panelaux::segment + 0x0621;
        constexpr auto inUseHigh = panelaux::segment + 0x0622;
        if (regs.words && regs.count > inUseHigh) {
            const uint32_t high = regs.words[inUseHigh], low = regs.words[inUseLow];
            const uint32_t config = regs.words[surfaceConfig], surfacePitch = regs.words[pitch];
            const uint32_t control = regs.words[flipControl];
            if (high != 0xffffffffu && low != 0xffffffffu && (high || low) &&
                low == regs.words[inUseLow] && high == regs.words[inUseHigh] &&
                config != 0xffffffffu && surfacePitch != 0xffffffffu && control != 0xffffffffu) {
                fb->setProperty("XingyaoHUBP0SurfaceInUse", (static_cast<uint64_t>(high) << 32) | low, 64);
                fb->setProperty("XingyaoHUBP0SurfaceConfig", config, 32);
                fb->setProperty("XingyaoHUBP0SurfacePitch", surfacePitch, 32);
                fb->setProperty("XingyaoHUBP0FlipControl", control, 32);
            }
        }
    }
    if (enabled) {
        activeFramebuffer = fb;
        activeSink = selected;
        // Read the selected eDP table entry, not MAX_LINK_RATE (zero in table mode).
        auto r=registers(map); uint8_t idx=0, rate[2]={}, caps[4]={}, conf[11]={};
        if(selected.channel==0 && r.transfer(0,false,0x115,&idx,1) &&
           r.transfer(0,false,0x10+2*(idx&7),rate,2) && r.transfer(0,false,0,caps,4) &&
           r.transfer(0,false,0x100,conf,11)) {
            unsigned mbps=(rate[0]+256u*rate[1])/5;
            fb->setProperty("XY48LinkMbps",mbps,32);
            fb->setProperty("XY48TPS4",(caps[3]&128)!=0);
            fb->setProperty("XY48TPS3",(caps[2]&64)!=0);
            fb->setProperty("XY48LinkConfig",conf,sizeof(conf));
            fb->setProperty("XY48Panel",idx==3 && mbps==8100 && conf[0]==0 && (conf[1]&31)==4 && (conf[10]&1));
        }
        panelMap = map;
        sliderLevel = sliderForLuminance(selected.milliNits);
        requestedLevel = selected.milliNits;
        wantsBlank = auxBlanked = false;
        __atomic_store_n(&xingyaoDamageCopyEnabled, damageCopyRouted ? 1u : 0u, __ATOMIC_RELEASE);
        fb->setProperty("XingyaoDamageCopy", damageCopyRouted);
        fb->setProperty("XingyaoAUXBrightnessCeilingMilliNits", sdc4203Peak, 32);
        fb->setProperty("XingyaoOLEDSleepAvailable", oledSleep);
    } else {
        map->release();
    }
    IOLockUnlock(panelLock);
    fb->setProperty("XingyaoAUXProbeCount", candidates, 32);
    fb->setProperty("XingyaoAUXBrightnessActive", enabled);
    return true;
}

void framebufferStop(IOService *fb, IOService *provider) {
    IOLockLock(panelLock);
    if (activeFramebuffer == fb) {
        __atomic_store_n(&xingyaoDamageCopyEnabled, 0u, __ATOMIC_RELEASE);
        panelMap->release();
        panelMap = nullptr;
        activeFramebuffer = nullptr;
        wantsBlank = auxBlanked = false;
        if (__atomic_load_n(&blankingVblankOwner, __ATOMIC_RELAXED) == fb) {
            __atomic_store_n(&blankingVblankOwner, static_cast<IOService *>(nullptr), __ATOMIC_RELEASE);
            vblankParked = false;
        }
    }
    IOLockUnlock(panelLock);
    originalStop(fb, provider);
}

// panelLock protects the AUX transfer and the sleep state.
bool blankOledLocked() {
    if (auxBlanked) return true;
    uint8_t disabled = 0;
    if (!registers(panelMap).transfer(activeSink.channel, true, 0x32f, &disabled, 1))
        return false;
    auxBlanked = true;
    return true;
}

static unsigned powerEpoch;
static bool xyTraining=false;
static bool setOnce(IOService *fb, uint32_t level, unsigned attempt, unsigned &epoch, bool &retry) {
    IOLockLock(panelLock);
    retry=false;
    if (!attempt) epoch=powerEpoch;
    else if (epoch!=powerEpoch || activeFramebuffer!=fb || !auxBlanked || wantsBlank) {
        IOLockUnlock(panelLock);
        return false;
    }
    if (activeFramebuffer != fb || (!oledSleep && !level)) {
        IOLockUnlock(panelLock);
        return originalSetBrightness(fb, level);
    }
    if(xyTraining){
        if(level)sliderLevel=level>sliderMax?sliderMax:level;
        IOLockUnlock(panelLock);return false;
    }
    auto access = registers(panelMap);
    uint8_t power = 0;
    if (oledSleep && wantsBlank) {
        if (level) {
            // A brightness event during the transition must not program
            // luminance, even if the first AUX blank was rejected.
            sliderLevel = level > sliderMax ? sliderMax : level;
            IOLockUnlock(panelLock);
            return true;
        }
        const bool changed = !auxBlanked;
        const bool ok = blankOledLocked();
        IOLockUnlock(panelLock);
        fb->setProperty("XingyaoOLEDBlanked", ok);
        if (changed || !ok) SYSLOG("xypanel", "OLED sleep AUX enable=0: %s", ok ? "ok" : "failed");
        return ok;
    }
    panelaux::Sink current {};
    const bool resuming = oledSleep && auxBlanked;
    uint8_t lanes[3]={};
    const bool sampled=resuming && access.transfer(activeSink.channel,false,0x202,lanes,3);
    const bool locked=sampled && lanes[0]==0x77 && lanes[1]==0x77 && (lanes[2]&1) && lanes[2]!=0xff;
    const bool pipe=access.words && access.count>0x63d4 && access.words[0x4fea]==3079 &&
        access.words[0x4fef]==1919 && (access.words[0x5001]&1) && (access.words[0x55cc]&1) &&
        (access.words[0x63d4]&0x10) && !(access.words[0x4d14]&1) && access.words[0x3ac9]==0;
    const bool ready = (!resuming || (locked && pipe)) && panelaux::readSink(access, activeSink.channel, current) &&
        (panelaux::activeAmdOled(current) || (resuming && (current.sinkCaps & 0x11) == 0x11 &&
            current.mode != 0xff && !(current.mode & 0x80)));
    const auto clamped = level > sliderMax ? sliderMax : level;
    const uint32_t targetLevel = luminanceForSlider(clamped);
    uint8_t bytes[] = {static_cast<uint8_t>(targetLevel), static_cast<uint8_t>(targetLevel >> 8),
        static_cast<uint8_t>(targetLevel >> 16), static_cast<uint8_t>(targetLevel >> 24), 0, 0};
    bool ok = ready && access.transfer(activeSink.channel, true, 0x320, bytes, sizeof(bytes));
    if (ok && resuming) {
        power = 1;
        ok = (current.sourceControl == 1 || access.transfer(activeSink.channel, true, 0x32e, &power, 1)) &&
            access.transfer(activeSink.channel, true, 0x32f, &power, 1);
        uint8_t ack[2]={};
        if (ok) ok=access.transfer(activeSink.channel,false,0x32e,ack,2) && ack[0]==1 && ack[1]==1;
        if (ok) auxBlanked = false;
    }
    // The native driver's saved level can change while blanked. Retain it for a
    // wake retry even if the AUX channel was not ready for the first request.
    retry = resuming && !ok;
    if (ok || resuming) sliderLevel = clamped;
    if (ok) requestedLevel = targetLevel;
    IOLockUnlock(panelLock);
    if (resuming) {
        const unsigned bits=sampled ? (static_cast<unsigned>(lanes[0]) | (static_cast<unsigned>(lanes[1])<<8) | (static_cast<unsigned>(lanes[2])<<16)) : 0xffffffffu;
        fb->setProperty("XingyaoWakeDPCD", bits, 32);
        SYSLOG("xypanel", "native reveal epoch=%u attempt=%u lanes=%x restored=%u",epoch,attempt,bits,ok);
    }
    fb->setProperty("XingyaoAUXBrightnessWriteOK", ok);
    if (ok) fb->setProperty("XingyaoAUXBrightnessRequestedMilliNits", targetLevel, 32);
    if (resuming && ok) {
        fb->setProperty("XingyaoOLEDBlanked", false);
        SYSLOG("xypanel", "OLED wake restored %u millinits", targetLevel);
    }
    return ok;
}

// Only PhxAMDFB backlightWrite may reveal. It owns the fresh flip and timeout.
bool setBrightness(IOService *fb, uint32_t level) {
    unsigned epoch=0;
    bool retry=false;
    for (unsigned attempt=0; attempt<5; ++attempt) {
        if (attempt) IOSleep(attempt==1?10:25);
        if (setOnce(fb,level,attempt,epoch,retry)) return true;
        if (!retry) break;
    }
    return false;
}

bool readBrightness(IOService *fb, uint32_t *level) {
    IOLockLock(panelLock);
    const bool active = oledSleep && activeFramebuffer == fb && level;
    if (active) *level = sliderLevel;
    IOLockUnlock(panelLock);
    return active || originalReadBrightness(fb, level);
}

void displayPower(IOService *fb, bool on) {
    IOLockLock(panelLock);
    const bool active = oledSleep && activeFramebuffer == fb;
    if (active) {
        if (wantsBlank == on) ++powerEpoch;
        wantsBlank = !on;
        if (on) resumeVblankLocked(fb);
    }
    IOLockUnlock(panelLock);
    originalDisplayPower(fb, on);
    if (!active) return;
    if (!on) {
        // The framebuffer can skip backlightWrite when its logical dark flag
        // is already set. Reconcile the physical panel before returning.
        IOLockLock(panelLock);
        const bool retry = activeFramebuffer == fb && wantsBlank && !auxBlanked;
        const bool blanked = retry && blankOledLocked();
        if (originalVblank && activeFramebuffer == fb && wantsBlank && auxBlanked &&
            !__atomic_load_n(&blankingVblankOwner, __ATOMIC_RELAXED)) {
            // Finish CoreDisplay's current power transaction before parking VBL.
            clock_interval_to_deadline(250, kMillisecondScale, &vblankParkDeadline);
            __atomic_store_n(&blankingVblankOwner, fb, __ATOMIC_RELEASE);
        }
        IOLockUnlock(panelLock);
        if (retry) fb->setProperty("XingyaoOLEDBlanked", blanked);
        return;
    }


}

IOReturn setPowerState(IOService *fb, unsigned long ordinal, IOService *policy) {
    if (!oledSleep) return originalPowerState(fb, ordinal, policy);
    if (!ordinal) {
        displayPower(fb, false);
    } else {
        IOLockLock(panelLock);
        resumeVblankLocked(fb);
        IOLockUnlock(panelLock);
    }
    const auto result = originalPowerState(fb, ordinal, policy);
    if (ordinal) displayPower(fb, true);
    return result;
}

int xyTrainingControl SYSCTL_HANDLER_ARGS {
    int v=0;
    if(!req->newptr)return EINVAL;
    if(req->newlen!=sizeof(v) || SYSCTL_IN(req,&v,sizeof(v)) || v<0 || v>2)return EINVAL;
    IOLockLock(panelLock);
    auto fb=activeFramebuffer;
    if(!fb || !oledSleep || activeSink.channel!=0){IOLockUnlock(panelLock);return ENXIO;}
    if(v==1){xyTraining=true;auxBlanked=true;++powerEpoch;}
    if(v==0)xyTraining=false;
    bool reveal=v==2 && !xyTraining && !wantsBlank && auxBlanked;
    uint32_t level=sliderLevel;
    if(reveal)fb->retain();
    IOLockUnlock(panelLock);
    if(reveal){bool ok=setBrightness(fb,level);fb->release();return ok?0:EIO;}
    return 0;
}
SYSCTL_PROC(_debug, OID_AUTO, xy48_training, CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_LOCKED,
    0,0,xyTrainingControl,"I","Serialize SDC4203 reconstruction and retry native reveal");
int oledStatus SYSCTL_HANDLER_ARGS {
    IOLockLock(panelLock);
    if (!activeFramebuffer || xyTraining) { IOLockUnlock(panelLock); return ENXIO; }
    const auto access = registers(panelMap);
    panelaux::Sink live {};
    uint32_t average = 0, peak = 0;
    const bool sinkRead = panelaux::readSink(access, activeSink.channel, live);
    const bool feedback = panelaux::readLuminance(access, activeSink.channel, average, peak);
    const auto requested = requestedLevel, slider = sliderLevel;
    const auto blanked = auxBlanked;
    IOLockUnlock(panelLock);
    char message[236];
    const auto length = snprintf(message, sizeof message,
        "slider=%u requested_mnits=%u sink_read=%u source_enabled=%u source_mnits=%u feedback_valid=%u avg_mnits=%u peak_mnits=%u blanked=%u",
        slider, requested, sinkRead, live.sourceEnabled, live.milliNits, feedback, average, peak, blanked);
    return SYSCTL_OUT(req, message, length + 1);
}
SYSCTL_PROC(_debug, OID_AUTO, xingyao_oled, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED,
    0, 0, oledStatus, "A", "Live SDC4203 AMD AUX brightness and luminance feedback");

int scanoutStatus SYSCTL_HANDLER_ARGS {
    IOLockLock(panelLock);
    auto map = auxBlanked ? nullptr : panelMap;
    if (map) map->retain();
    IOLockUnlock(panelLock);
    if (!map) return ENXIO;
    const auto reg = registers(map);
    if (!reg.words || reg.count <= panelrefresh::counter || !(reg.words[panelrefresh::control] & 1)) {
        map->release();
        return ENXIO;
    }
    const auto h = reg.words[panelrefresh::hTotal], v = reg.words[panelrefresh::vTotal];
    const auto milliHz = panelrefresh::sampleMilliHz(reg.words);
    const bool stable = h == reg.words[panelrefresh::hTotal] && v == reg.words[panelrefresh::vTotal];
    map->release();
    if (!stable || !milliHz) return EAGAIN;
    char message[120];
    const auto length = snprintf(message, sizeof message, "htotal=%u vtotal=%u millihz=%u", h + 1, v + 1, milliHz);
    return SYSCTL_OUT(req, message, length + 1);
}
SYSCTL_PROC(_debug, OID_AUTO, xingyao_scanout, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED,
    0, 0, scanoutStatus, "A", "Live SDC4203 scan-out timing measured from OTG0");
SYSCTL_QUAD(_debug, OID_AUTO, xingyao_scanout_bytes_skipped, CTLFLAG_RD | CTLFLAG_LOCKED,
    &xingyaoDamageBytesSkipped, "Identical BGRA scanout bytes left in place");

bool hasDDC(IOService *fb, IOIndex index) {
    if (__atomic_load_n(&ddcReady, __ATOMIC_ACQUIRE) && target(fb)) return index == 0;
    return originalHasDDC(fb, index);
}

IOReturn readDDC(IOService *fb, IOIndex index, UInt32 block, IOSelect type,
                 IOOptionBits options, UInt8 *data, IOByteCount *length) {
    if (type != 0 || !__atomic_load_n(&ddcReady, __ATOMIC_ACQUIRE) || !target(fb))
        return originalReadDDC(fb, index, block, type, options, data, length);
    if (index != 0 || !data || !length || *length < 128) return kIOReturnBadArgument;
    if (!block || block > sizeof(panelEDID) / 128) return kIOReturnNoDevice;
    memcpy(data, panelEDID + (block - 1) * 128, 128);
    *length = 128;
    fb->setProperty("XingyaoPanelBridgeEDID", true);
    if (__atomic_fetch_add(&reads, 1, __ATOMIC_RELAXED) < 6)
        SYSLOG("xypanel", "served original SDC4203 EDID block %u", block);
    return kIOReturnSuccess;
}

IOReturn connection(IOService *fb, IOIndex index, IOSelect attr, uintptr_t *value) {
    // hddc is a capability query with no output value. The old Phx method rejects
    // null value pointers before it reaches the generic IOGraphics handler.
    if (__atomic_load_n(&ddcReady, __ATOMIC_ACQUIRE) && index == 0 &&
        attr == kConnectionSupportsHLDDCSense && target(fb)) return kIOReturnSuccess;
    return originalConnection(fb, index, attr, value);
}

IOReturn modeInfo(IOService *fb, IODisplayModeID mode, IODisplayModeInformation *info) {
    auto result = originalModeInfo(fb, mode, info);
    if (result == kIOReturnSuccess && info && mode == 1 && target(fb) &&
        info->nominalWidth == 2880 && info->nominalHeight == 1800) {
        info->flags |= kDisplayModeNativeFlag | kDisplayModeBuiltInFlag;
        if (nativeGammaUnsupported) info->flags &= ~kFramebufferSupportsGammaCorrection;
        info->imageWidth = panelEDID[21] * 10;
        info->imageHeight = panelEDID[22] * 10;
        if (useHiDPI) info->flags |= kDisplayModeValidForHiResFlag | kDisplayModeAcceleratorBackedFlag;
    }
    return result;
}

bool verifiedPhxAccel(mach_vm_address_t base, size_t size) {
    constexpr uint8_t uuid[] {110,66,42,106,69,60,50,254,159,66,47,253,145,205,164,106};
    if (!base || size < sizeof(mach_header_64)) return false;
    const auto image = reinterpret_cast<const mach_header_64 *>(base);
    if (image->magic != MH_MAGIC_64 || image->filetype != MH_KEXT_BUNDLE ||
        image->sizeofcmds > size - sizeof(*image)) return false;
    size_t remaining = image->sizeofcmds;
    auto cursor = reinterpret_cast<const uint8_t *>(image + 1);
    for (uint32_t i = 0; i < image->ncmds; ++i) {
        if (remaining < sizeof(load_command)) return false;
        auto command = reinterpret_cast<const load_command *>(cursor);
        if (command->cmdsize < sizeof(*command) || command->cmdsize > remaining) return false;
        if (command->cmd == LC_UUID && command->cmdsize == sizeof(uuid_command))
            return memcmp(reinterpret_cast<const uuid_command *>(cursor)->uuid, uuid, sizeof(uuid)) == 0;
        remaining -= command->cmdsize;
        cursor += command->cmdsize;
    }
    return false;
}

void fixGamma(KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    constexpr uint8_t noOp[] {0x55, 0x48, 0x89, 0xe5, 0x31, 0xc0, 0x5d, 0xc3};
    constexpr uint8_t unsupported[] {0xb8, 0xc7, 0x02, 0x00, 0xe0, 0xc3, 0x90, 0x90};
    const char *const symbols[] {"__ZN8PhxAMDFB13setGammaTableEjjjPvb",
                                 "__ZN8PhxAMDFB13setGammaTableEjjjPv"};
    uint8_t *methods[arrsize(symbols)] {};
    for (unsigned i = 0; i < arrsize(symbols); ++i) {
        methods[i] = patcher.solveSymbol<uint8_t *>(id, symbols[i], base, size);
        if (!methods[i] || memcmp(methods[i], noOp, sizeof(noOp)) != 0) {
            patcher.clearError();
            return;
        }
    }
    KernelPatcher::LookupPatch patch {&kexts[1], noOp, unsupported, sizeof(noOp), 1};
    for (auto method : methods) {
        patcher.applyLookupPatch(&patch, method, sizeof(noOp));
        patcher.clearError();
    }
    nativeGammaUnsupported = memcmp(methods[0], unsupported, sizeof(unsupported)) == 0 &&
                             memcmp(methods[1], unsupported, sizeof(unsupported)) == 0;
}

void routeVblank(KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    constexpr uint8_t entry[] {0xf6, 0x87, 0x88, 0x02, 0x00, 0x00, 0x01, 0x0f, 0x85, 0xd0, 0x01, 0x00, 0x00,
                              0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x53, 0x48, 0x83, 0xec, 0x18, 0x48, 0x89, 0xfb};
    auto code = patcher.solveSymbol<uint8_t *>(id, "__ZN8PhxAMDFB7vblFireEPvS0_", base, size);
    if (code && memcmp(code, entry, sizeof(entry)) == 0) {
        // Keep the original fStopping branch in place. The following 16
        // straight-line bytes contain neither a branch nor a RIP operand.
        constexpr size_t stoppingGuard = 13;
        // RouteRequest publishes the original trampoline before the jump
        // is installed, including when the target was already running.
        KernelPatcher::RouteRequest route {nullptr, vblankTick, originalVblank};
        route.from = reinterpret_cast<mach_vm_address_t>(code + stoppingGuard);
        if (!patcher.routeMultipleLong(id, &route, 1, base, size)) originalVblank = nullptr;
    }
    patcher.clearError();
}

IOReturn traceAgdcAttribute(void *device, unsigned command, unsigned long *input, unsigned long inputSize,
                           unsigned long *output, unsigned long *outputSize, void *arguments) {
    uint32_t header[2] {};
    const bool capabilityQuery = command == 0x711 && input && inputSize == 0x196c;
    if (capabilityQuery) memcpy(header, input, sizeof(header));
    const auto result = originalAgdcAttribute(device, command, input, inputSize, output, outputSize, arguments);
    if (capabilityQuery && __atomic_fetch_add(&agdcTraceCount, 1, __ATOMIC_RELAXED) < 32) {
        SYSLOG("xypanel", "AGDC 0x711 head=%u type=%#x result=%#x",
            header[0], header[1], static_cast<unsigned>(result));
    }
    return result;
}

void routeAgdcTrace(KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    constexpr char symbol[] = "__ZN16PhxDeviceControl24vendor_doDeviceAttributeEjPmmS0_S0_P25IOExternalMethodArguments";
    constexpr uint8_t entry[] {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55,
                               0x41, 0x54, 0x53, 0x48, 0x81, 0xec, 0x88, 0x00, 0x00, 0x00};
    auto code = patcher.solveSymbol<uint8_t *>(id, symbol, base, size);
    if (code && memcmp(code, entry, sizeof(entry)) == 0) {
        KernelPatcher::RouteRequest route {symbol, traceAgdcAttribute, originalAgdcAttribute};
        patcher.routeMultipleLong(id, &route, 1, base, size);
    }
    patcher.clearError();
}

void routeDamageCopy(KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    constexpr char symbol[] = "__ZN14NMXDisplayPipe18performTransactionEP30IOAccelDisplayPipeTransaction2";
    constexpr size_t copyLoopOffset = 0x11c7;
    constexpr uint8_t loop[] {
        0x66,0x41,0x0f,0x38,0x2a,0x04,0x24,0x66,0x41,0x0f,0x38,0x2a,0x4c,0x24,0x10,
        0x66,0x41,0x0f,0x38,0x2a,0x54,0x24,0x20,0x66,0x41,0x0f,0x38,0x2a,0x5c,0x24,0x30,
        0x66,0x41,0x0f,0xe7,0x07,0x66,0x41,0x0f,0xe7,0x4f,0x10,0x66,0x41,0x0f,0xe7,0x57,0x20,
        0x66,0x41,0x0f,0xe7,0x5f,0x30,0x49,0x83,0xc4,0x40,0x49,0x83,0xc7,0x40,0x48,0x83,
        0xe8,0x40,0x75,0xbc,
    };
    constexpr uint8_t resume[] {0x48,0x8d,0x85,0x30,0xff,0xff,0xff,0x66,0x0f,0x6f,0x00};
    auto transaction = patcher.solveSymbol<uint8_t *>(id, symbol, base, size);
    const auto address = reinterpret_cast<mach_vm_address_t>(transaction);
    if (!transaction || address < base || address - base >= size ||
        size - (address - base) < copyLoopOffset + sizeof(loop) + sizeof(resume)) {
        patcher.clearError();
        return;
    }
    auto entry = transaction + copyLoopOffset;
    auto next = entry + sizeof(loop);
    if (memcmp(entry, loop, sizeof(loop)) || memcmp(next, resume, sizeof(resume))) return;
    xingyaoDamageCopyResume = reinterpret_cast<uintptr_t>(next);
    KernelPatcher::RouteRequest route {nullptr, xingyaoDamageCopyRow};
    route.from = reinterpret_cast<mach_vm_address_t>(entry);
    damageCopyRouted = patcher.routeMultipleLong(id, &route, 1, base, size);
    patcher.clearError();
}

void onKextLoad(void *, KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    if (id == kexts[1].loadIndex && !originalHasDDC && verifiedPhxAccel(base, size)) {
        // PhxAMDFB overrides both methods. Route only the F4B031B3 build.
        KernelPatcher::RouteRequest routes[] {
            {"__ZN8PhxAMDFB13hasDDCConnectEi", hasDDC, originalHasDDC},
            {"__ZN8PhxAMDFB11getDDCBlockEijjjPhPy", readDDC, originalReadDDC},
        };
        // Both prologues branch before byte 14. Refuse a long trampoline.
        bool ok = patcher.routeMultipleShort(id, routes, arrsize(routes), base, size);
        __atomic_store_n(&ddcReady, ok && originalHasDDC && originalReadDDC, __ATOMIC_RELEASE);
        SYSLOG("xypanel", "PhxAMDFB DDC routes %s", ddcReady ? "ready" : "unavailable");
        patcher.clearError();
    }
    if (id == kexts[1].loadIndex && !originalConnection && verifiedPhxAccel(base, size)) {
        const bool validated = verifiedPhxAccel(base, size);
        if (validated && !checkKernelArgument("-xyoldgamma")) fixGamma(patcher, id, base, size);
        if (validated && !checkKernelArgument("-xyagdctraceoff")) routeAgdcTrace(patcher, id, base, size);
        if (validated && !checkKernelArgument("-xynodamagecopy")) routeDamageCopy(patcher, id, base, size);
        // Symbols independently verified in the PhxAccel extracted from Data.
        KernelPatcher::RouteRequest route {"__ZN8PhxAMDFB25getAttributeForConnectionEijPm", connection, originalConnection};
        bool ok = patcher.routeMultiple(id, &route, 1, base, size);
        SYSLOG("xypanel", "PhxAMDFB DDC capability route %s", ok ? "ready" : "unavailable");
        patcher.clearError();
        KernelPatcher::RouteRequest mode {"__ZN8PhxAMDFB28getInformationForDisplayModeEiP24IODisplayModeInformation", modeInfo, originalModeInfo};
        ok = patcher.routeMultiple(id, &mode, 1, base, size);
        SYSLOG("xypanel", "native panel metadata route %s; HiDPI eligibility %d", ok ? "ready" : "unavailable", useHiDPI);
        patcher.clearError();
        if (tryHighRefresh) {
            KernelPatcher::RouteRequest refresh {"__ZN8PhxAMDFB14measureRefreshEv", measureRefresh, originalMeasureRefresh};
            ok = patcher.routeMultiple(id, &refresh, 1, base, size);
            SYSLOG("xypanel", "native 120 Hz timing route %s", ok ? "ready" : "unavailable");
            patcher.clearError();
        }
        if (probeAux && panelLock) {
            if (applyBrightness) {
                KernelPatcher::RouteRequest brightnessRoutes[] {
                    {"__ZN8PhxAMDFB4stopEP9IOService", framebufferStop, originalStop},
                    {"__ZN8PhxAMDFB14backlightWriteEj", setBrightness, originalSetBrightness},
                };
                if (!patcher.routeMultiple(id, brightnessRoutes, arrsize(brightnessRoutes), base, size))
                    applyBrightness = false;
                patcher.clearError();
                if (oledSleep && applyBrightness) {
                    KernelPatcher::RouteRequest powerRoutes[] {
                        {"__ZN8PhxAMDFB13backlightReadEPj", readBrightness, originalReadBrightness},
                        {"__ZN8PhxAMDFB12displayPowerEb", displayPower, originalDisplayPower},
                        {"__ZN8PhxAMDFB13setPowerStateEmP9IOService", setPowerState, originalPowerState},
                    };
                    oledSleep = patcher.routeMultiple(id, powerRoutes, arrsize(powerRoutes), base, size);
                    patcher.clearError();
                    if (oledSleep && validated && !checkKernelArgument("-xyvblnosleep"))
                        routeVblank(patcher, id, base, size);
                }
            }
            KernelPatcher::RouteRequest probe {"__ZN8PhxAMDFB5startEP9IOService", framebufferStart, originalStart};
            ok = patcher.routeMultiple(id, &probe, 1, base, size);
            SYSLOG("xypanel", "panel AUX probe route %s; live brightness trial %d", ok ? "ready" : "unavailable", applyBrightness);
            patcher.clearError();
        }
    }
}

const char *disableArgs[] = {"-xypaneloff"};
void start() {
    charge::start();
    if (!checkKernelArgument("-xypanel")) return;
    useHiDPI = checkKernelArgument("-xyhidpi");
    tryHighRefresh = checkKernelArgument("-xy120hz");
    applyBrightness = checkKernelArgument("-xyauxbrightness");
    probeAux = applyBrightness || checkKernelArgument("-xyauxprobe");
    if (probeAux) {
        panelLock = IOLockAlloc();
        if (panelLock) {
            sysctl_register_oid(&sysctl__debug_xy48_training);
            sysctl_register_oid(&sysctl__debug_xingyao_oled);
            sysctl_register_oid(&sysctl__debug_xingyao_scanout);
            sysctl_register_oid(&sysctl__debug_xingyao_scanout_bytes_skipped);
        }
    }
    oledSleep = applyBrightness && checkKernelArgument("-xyoledsleep");
    if (lilu.onKextLoad(kexts, arrsize(kexts), onKextLoad) != LiluAPI::Error::NoError)
        SYSLOG("xypanel", "could not register driver callbacks");
    else SYSLOG("xypanel", "1.6.0 SDC4203 bridge loaded");
}
}

PluginConfiguration ADDPR(config) {
    xStringify(PRODUCT_NAME), parseModuleVersion(xStringify(MODULE_VERSION)), LiluAPI::AllowNormal,
    disableArgs, arrsize(disableArgs), nullptr, 0, nullptr, 0,
    KernelVersion::Tahoe, KernelVersion::Tahoe, start,
};

