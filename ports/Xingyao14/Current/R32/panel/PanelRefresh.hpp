#pragma once

#include <kern/clock.h>
#include <mach/mach_time.h>

namespace panelrefresh {
constexpr uint32_t segment = 0x34c0;
constexpr uint32_t hTotal = segment + 0x1b2a;
constexpr uint32_t vTotal = segment + 0x1b2f;
constexpr uint32_t vBlank = segment + 0x1b36;
constexpr uint32_t control = segment + 0x1b41;
constexpr uint32_t counter = segment + 0x1b4c;
constexpr uint32_t frameMask = 0xffffff;

inline uint32_t sampleMilliHz(const volatile uint32_t *reg) {
    const auto start = mach_absolute_time();
    const auto first = reg[counter] & frameMask;
    IOSleep(250);
    const auto delta = (reg[counter] - first) & frameMask;
    uint64_t ns;
    absolutetime_to_nanoseconds(mach_absolute_time() - start, &ns);
    return ns ? static_cast<uint32_t>(delta * 1000000000000ull / ns) : 0;
}

inline bool try120(IOService *fb, IOMemoryMap *map) {
    if (map->getLength() < (counter + 1) * sizeof(uint32_t)) return false;
    auto reg = reinterpret_cast<volatile uint32_t *>(map->getVirtualAddress());
    if (!reg || !(reg[control] & 1) || reg[hTotal] != 3079 || reg[vTotal] != 3839) return false;
    const auto blanking = reg[vBlank];
    const auto blankStart = blanking & 0x7fff;
    const auto blankEnd = (blanking >> 16) & 0x7fff;
    if (blankStart <= blankEnd || blankStart - blankEnd != 1800 || blankStart > 1912) return false;
    const auto before = sampleMilliHz(reg);
    if (before < 57000 || before > 63000) return false;

    // Both Windows 120 Hz and Tahoe 60 Hz use a 709.63 MHz clock and 3080
    // pixels per line. Only the extended vertical porch is shortened.
    const auto frame = reg[counter] & frameMask;
    for (unsigned i = 0; i < 1000 && (reg[counter] & frameMask) == frame; ++i) IODelay(20);
    if ((reg[counter] & frameMask) == frame || reg[vTotal] != 3839 || reg[vBlank] != blanking) return false;
    reg[vTotal] = 1919;
    const auto after = sampleMilliHz(reg);
    const bool accepted = reg[vTotal] == 1919 && after >= 114000 && after <= 126000;
    if (!accepted) {
        reg[vTotal] = 3839;
        IOSleep(20);
    }
    fb->setProperty("XingyaoNativeRefreshMeasuredMilliHz", accepted ? after : before, 32);
    SYSLOG("xypanel", "SDC4203 native refresh trial %u -> %u mHz, %s", before, after, accepted ? "active" : "restored");
    return accepted;
}
}
