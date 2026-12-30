//
//  phx_ih_logic.h — Pure, host-testable OSSSYS IH v6.0 ring-drain, RPTR_REARM loop,
//                   waiter-wakeup classification, and fallback-deadline policy for
//                   PhxBringup Build 79 (AMD Phoenix / Radeon 780M).
//
//  Zero kernel headers: compiled both inside PhxBringup.kext and under host ASan+UBSan
//  (test_phx_ih_logic_unit.cpp).
//
#ifndef PHX_IH_LOGIC_H
#define PHX_IH_LOGIC_H

#include <stdint.h>

namespace phxih {

static constexpr uint32_t kDefaultPtrMask   = 4095u;  // 4 KiB IH ring
static constexpr uint32_t kIvStrideBytes    = 32u;    // 8 DW per IH v6.0 IV
static constexpr int      kMaxRearmPasses   = 8;      // bounded Linux amdgpu_ih_process() rearm loop
static constexpr int      kDefaultFallbackUs = 25000; // Build 81: 25 ms watchdog (~1.5x 60Hz frame; cuts benign heavy-frame busy_to wakeups)
static constexpr uint32_t kMinFallbackUs    = 250u;
static constexpr uint32_t kMaxFallbackUs    = 50000u;

struct DrainResult {
    bool     overflow;      // WPTR bit 0 set (needs 0->1->0 WPTR_OVERFLOW_CLEAR)
    bool     wroteRptr;     // true if IH_RB_RPTR must be written to newRptr (arms RPTR_REARM MSI)
    uint32_t newRptr;       // updated read pointer (masked to ring)
    uint32_t cleanWptr;     // masked write pointer (bit 0 cleared)
    uint32_t ivCount;       // number of 32-byte IVs drained in this pass
    uint32_t lastIdx;       // byte offset of newest IV (valid when ivCount > 0)
};

// Pure single-pass IH v6.0 drain step.
// Caller invokes in a loop (up to kMaxRearmPasses): if wroteRptr is true, writes IH_RB_RPTR = newRptr
// and re-reads *ihWptrCpu; loop stops as soon as a pass sees cleanWptr == newRptr with !overflow.
static inline DrainResult drainStep(uint32_t curRptr, uint32_t rawWptr, uint32_t ptrMask) {
    DrainResult r{};
    r.overflow  = (rawWptr & 1u) != 0u;
    r.cleanWptr = (rawWptr & ~1u) & ptrMask;
    if (r.overflow) {
        // On overflow, advance rptr past wptr so the next writeback starts cleanly after clear.
        r.newRptr   = (r.cleanWptr + kIvStrideBytes) & ptrMask;
        r.wroteRptr = true;
        r.ivCount   = 0u;
        r.lastIdx   = (r.cleanWptr - kIvStrideBytes) & ptrMask;
        return r;
    }
    const uint32_t maskedCur = curRptr & ptrMask;
    if (maskedCur != r.cleanWptr) {
        r.ivCount   = ((r.cleanWptr - maskedCur) & ptrMask) >> 5;
        r.lastIdx   = (r.cleanWptr - kIvStrideBytes) & ptrMask;
        r.newRptr   = r.cleanWptr;
        r.wroteRptr = true;
    } else {
        r.newRptr   = maskedCur;
        r.wroteRptr = false;
        r.ivCount   = 0u;
        r.lastIdx   = 0u;
    }
    return r;
}

enum class WaitOutcome : uint8_t {
    WakeByIrq   = 0, // MSI arrived before fallback deadline
    MissedIrq   = 1, // Fallback deadline expired AND fence had ALREADY retired (true missed/late MSI)
    BusyTimeout = 2  // Fallback deadline expired while GPU is still executing (benign long frame)
};

static inline WaitOutcome classifyWait(bool byIrq, uint64_t retiredAfter, uint64_t target) {
    if (byIrq)
        return WaitOutcome::WakeByIrq;
    return (retiredAfter >= target) ? WaitOutcome::MissedIrq : WaitOutcome::BusyTimeout;
}

static inline uint32_t clampFallbackUs(int rawUs, uint64_t remNs) {
    uint32_t fbUs = (rawUs < static_cast<int>(kMinFallbackUs))
                        ? kMinFallbackUs
                        : (rawUs > static_cast<int>(kMaxFallbackUs) ? kMaxFallbackUs
                                                                    : static_cast<uint32_t>(rawUs));
    const uint64_t remUs = (remNs + 999ull) / 1000ull;
    if (remUs > 0ull && remUs < static_cast<uint64_t>(fbUs))
        fbUs = static_cast<uint32_t>(remUs);
    return fbUs;
}

static inline bool shouldWakeWaiters(int32_t activeWaiters) {
    return activeWaiters > 0;
}

} // namespace phxih

#endif // PHX_IH_LOGIC_H
