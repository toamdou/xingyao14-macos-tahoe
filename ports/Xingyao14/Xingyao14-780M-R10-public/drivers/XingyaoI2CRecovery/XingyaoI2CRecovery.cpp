#include <Headers/kern_api.hpp>
#include <Headers/plugin_start.hpp>
#include <IOKit/IOLib.h>
#include <mach-o/loader.h>

namespace {
struct I2CMessage {
    uint16_t address;
    uint8_t *buffer;
    uint16_t flags;
    uint16_t length;
};
static_assert(sizeof(I2CMessage) == 24 && __builtin_offsetof(I2CMessage, flags) == 16);

using Prepare = IOReturn (*)(void *, I2CMessage *, int *);
Prepare originalPrepare;

// Offsets verified against this exact VoodooI2C image, including its reset path.
constexpr size_t abortOffset = 0x88;
constexpr size_t commandErrorOffset = 0xa8;
constexpr size_t messageErrorOffset = 0xc0;
constexpr size_t controllerNameOffset = 0xd0;
constexpr uint32_t arbitrationLost = 1u << 12;
constexpr uint32_t reasonBits = (1u << 23) - 1; // The high nine bits count flushed FIFO words.
constexpr uint16_t readFlag = 1;
constexpr uint16_t trackpadAddress = 0x2c;

const uint8_t expectedUuid[16] {
    0xa7, 0xe4, 0x25, 0x6d, 0x3e, 0xd8, 0x3c, 0xb9, 0x81, 0x2e, 0x17, 0x90, 0x9d, 0xcd, 0xde, 0x2b
};
const char prepareSymbol[] = "__ZN25VoodooI2CControllerDriver18prepareTransferI2CEP29VoodooI2CControllerBusMessagePi";
const char *paths[] = {"/Library/Extensions/VoodooI2C.kext/Contents/MacOS/VoodooI2C"};
KernelPatcher::KextInfo kexts[] = {
    {"com.alexandred.VoodooI2C", paths, arrsize(paths), {true}, {}, KernelPatcher::KextInfo::Unloaded},
};

bool knownImage(mach_vm_address_t base, size_t size) {
    if (!base || size < sizeof(mach_header_64)) return false;
    const auto header = reinterpret_cast<const mach_header_64 *>(base);
    if (header->magic != MH_MAGIC_64 || header->filetype != MH_KEXT_BUNDLE ||
        header->sizeofcmds > size - sizeof(*header)) return false;

    auto cursor = reinterpret_cast<const uint8_t *>(header + 1);
    size_t remaining = header->sizeofcmds;
    for (uint32_t i = 0; i < header->ncmds; ++i) {
        if (remaining < sizeof(load_command)) return false;
        const auto command = reinterpret_cast<const load_command *>(cursor);
        if (command->cmdsize < sizeof(*command) || command->cmdsize > remaining) return false;
        if (command->cmd == LC_UUID && command->cmdsize == sizeof(uuid_command)) {
            const auto info = reinterpret_cast<const uuid_command *>(cursor);
            return memcmp(info->uuid, expectedUuid, sizeof(expectedUuid)) == 0;
        }
        cursor += command->cmdsize;
        remaining -= command->cmdsize;
    }
    return false;
}

IOReturn prepare(void *self, I2CMessage *messages, int *count) {
    const auto result = originalPrepare(self, messages, count);
    if (result != kIOReturnError || !messages || !count || *count != 1 ||
        messages[0].address != trackpadAddress || messages[0].flags != readFlag ||
        !messages[0].buffer || !messages[0].length) return result;

    const auto object = static_cast<const uint8_t *>(self);
    const auto abortSource = *reinterpret_cast<const uint32_t *>(object + abortOffset);
    const auto commandError = *reinterpret_cast<const int *>(object + commandErrorOffset);
    const auto messageError = *reinterpret_cast<const int *>(object + messageErrorOffset);
    const auto name = *reinterpret_cast<const char *const *>(object + controllerNameOffset);
    if (commandError != 1 || messageError || (abortSource & reasonBits) != arbitrationLost ||
        !name || strcmp(name, "AMDI0010") != 0) return result;

    // The original helper stopped the controller before returning this abort.
    // We are still under the original I2C bus lock and command gate. Start
    // one new read through the same helper, which waits for bus-idle again.
    return originalPrepare(self, messages, count);
}

void onLoad(void *, KernelPatcher &patcher, size_t id, mach_vm_address_t base, size_t size) {
    if (id != kexts[0].loadIndex || !knownImage(base, size)) return;
    KernelPatcher::RouteRequest route {prepareSymbol, prepare, originalPrepare};
    if (patcher.routeMultiple(id, &route, 1, base, size))
        SYSLOG("xyi2c", "AMDI0010 touchpad arbitration recovery enabled");
    else
        patcher.clearError();
}

bool isH255() {
    uint32_t eax, ebx, ecx, edx;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(0), "c"(0));
    if (ebx != 0x68747541 || edx != 0x69746e65 || ecx != 0x444d4163) return false;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(1), "c"(0));
    return eax == 0x00a70f52;
}

const char *disableArgs[] = {"-xyi2coff"};
void start() {
    if (isH255()) lilu.onKextLoad(kexts, arrsize(kexts), onLoad);
}
}

PluginConfiguration ADDPR(config) {
    xStringify(PRODUCT_NAME), parseModuleVersion(xStringify(MODULE_VERSION)), LiluAPI::AllowNormal,
    disableArgs, arrsize(disableArgs), nullptr, 0, nullptr, 0,
    KernelVersion::Tahoe, KernelVersion::Tahoe, start,
};

#include <Library/plugin_start.cpp>
extern "C" {
kern_return_t _start(kmod_info_t *k, void *d) { return XingyaoI2CRecovery_kern_start(k, d); }
kern_return_t _stop(kmod_info_t *k, void *d) { return XingyaoI2CRecovery_kern_stop(k, d); }
KMOD_EXPLICIT_DECL(local.xingyao.I2CRecovery, "1.0.0", _start, _stop)
__private_extern__ kmod_start_func_t *_realmain = _start;
__private_extern__ kmod_stop_func_t *_antimain = _stop;
__private_extern__ int _kext_apple_cc = __APPLE_CC__;
}
