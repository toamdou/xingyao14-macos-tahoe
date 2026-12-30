#pragma once

#include <IOKit/IOLib.h>
#include <IOKit/pci/IOPCIDevice.h>

// DCN 3.1.4 native AUX transaction layout, from the local nullarc-760M
// phxbl.h and AMD's Linux dce_aux implementation.
namespace panelaux {
constexpr uint32_t segment = 0x34c0;
constexpr uint32_t auxBase = 0x1f50;
constexpr uint32_t auxStride = 0x1c;
constexpr uint32_t channelCount = 5;

struct Registers {
    volatile uint32_t *words;
    uint64_t count;

    bool transfer(uint32_t channel, bool write, uint32_t address, uint8_t *data, uint32_t size) const {
        enum { Control, Software, Arbiter, Interrupt, Status, Data = 6 };
        if (channel >= channelCount || !size || size > 16 || address >= (1u << 20)) return false;
        const uint32_t base = segment + auxBase + channel * auxStride;
        if (!words || base + Data >= count) return false;
        auto reg = words + base;
        if (!(reg[Control] & 1) || ((reg[Arbiter] >> 2) & 3) == 2) return false;

        reg[Arbiter] = (reg[Arbiter] & ~0x20000u) | 0x10000u;
        bool success = false;
        do {
            for (unsigned i = 0; i < 100 && ((reg[Arbiter] >> 2) & 3) == 0; ++i) IODelay(10);
            if (((reg[Arbiter] >> 2) & 3) != 1) break;
            reg[Interrupt] = reg[Interrupt] | 2;
            for (unsigned i = 0; i < 100 && (reg[Status] & 1); ++i) IODelay(10);
            if (reg[Status] & 1) break;

            reg[Software] = (reg[Software] & ~(0xf0u | 0x1f0000u)) | ((4 + (write ? size : 0)) << 16);
            auto fifo = reg[Data] & ~(0xff00u | 0x1f0000u | 1u | 0x80000000u);
            reg[Data] = fifo | 0x80000000u | (((write ? 0x80u : 0x90u) | (address >> 16)) << 8);
            reg[Data] = fifo | (((address >> 8) & 0xff) << 8);
            reg[Data] = fifo | ((address & 0xff) << 8);
            reg[Data] = fifo | ((size - 1) << 8);
            if (write) for (uint32_t i = 0; i < size; ++i) reg[Data] = fifo | (static_cast<uint32_t>(data[i]) << 8);
            reg[Software] = reg[Software] | 1;

            for (unsigned i = 0; i < 1000 && !(reg[Status] & 1); ++i) IODelay(10);
            const auto status = reg[Status];
            const auto received = (status >> 24) & 0x1f;
            if (!(status & 1) || (status & 0x2f0u) || received < (write ? 1 : size + 1)) break;
            reg[Data] = 0x80000001u;
            if ((reg[Data] >> 12) & 0xf) break;
            if (!write) for (uint32_t i = 0; i < size; ++i) {
                reg[Data] = 0x80000001u | ((i + 1) << 16);
                data[i] = static_cast<uint8_t>(reg[Data] >> 8);
            }
            success = true;
        } while (false);
        reg[Arbiter] = (reg[Arbiter] & ~0x10000u) | 0x20000u;
        return success;
    }
};

struct Sink {
    uint32_t channel;
    uint8_t edpVersion;
    uint8_t adjustment;
    uint8_t sinkCaps;
    uint8_t displayControl;
    uint8_t mode;
    uint8_t sourceControl;
    uint8_t sourceEnabled;
    uint32_t milliNits;
};

inline uint32_t little32(const uint8_t *bytes) {
    return static_cast<uint32_t>(bytes[0]) | (static_cast<uint32_t>(bytes[1]) << 8) |
        (static_cast<uint32_t>(bytes[2]) << 16) | (static_cast<uint32_t>(bytes[3]) << 24);
}

inline bool readSink(Registers registers, uint32_t channel, Sink &sink) {
    uint8_t edp[3] {}, control[2] {}, current[4] {}, source[2] {}, capability {};
    if (!registers.transfer(channel, false, 0x700, edp, sizeof(edp)) || !edp[0] || edp[0] > 0x0f) return false;
    const bool controlOk = registers.transfer(channel, false, 0x720, control, sizeof(control));
    const bool oled = registers.transfer(channel, false, 0x317, &capability, 1) && (capability & 0x11) == 0x11;
    if (oled) {
        registers.transfer(channel, false, 0x320, current, sizeof(current));
        registers.transfer(channel, false, 0x32e, source, sizeof(source));
    }
    sink = {channel, edp[0], edp[2], capability, control[0], control[1], source[0], source[1],
        little32(current)};
    if (!controlOk) sink.mode = 0xff;
    return true;
}

inline bool activeAmdOled(const Sink &sink) {
    return (sink.sinkCaps & 0x11) == 0x11 && sink.mode != 0xff &&
        !(sink.mode & 0x80) && sink.sourceControl == 1 && sink.sourceEnabled == 1 &&
        sink.milliNits >= 1000 && sink.milliNits <= 1000000;
}

inline bool readLuminance(Registers registers, uint32_t channel, uint32_t &average, uint32_t &peak) {
    uint8_t values[8] {};
    if (!registers.transfer(channel, false, 0x326, values, sizeof(values))) return false;
    peak = little32(values);
    average = little32(values + 4);
    return average && average <= peak && peak <= 1000000;
}
}
