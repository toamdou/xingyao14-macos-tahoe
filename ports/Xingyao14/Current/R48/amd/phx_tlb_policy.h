// phx_tlb_policy.h — Pure C++ per-VMID deferred GFXHUB TLB invalidation policy
// for PhxBringup Build 80+.
//
// Invariant:
//   - On vmMap() / vmUnmap(): when deferEnabled && hwBound && !suspended, mark
//     tlbDirty = true and skip immediate MMIO ENG17 flush (avoiding DisallowGfxOff
//     SMU wakes during background BO/IOSurface reaping and coalescing multi-BO
//     page-table updates into a single flush).
//   - On gpuSubmit(): if the context was JUST bound to a hardware VMID (which
//     already performed CTX_BASE programming + ENG17 flush), clear tlbDirty and
//     skip double flush; otherwise if tlbDirty is set, flush ENG17 ONCE before
//     ringing the doorbell and clear tlbDirty.
//   - On VMID unbind, suspend, S0i3 restore, or context free: clear tlbDirty
//     (subsequent rebind always performs an unconditional ENG17 flush).
//   - Never touches MMHUB (VCN) VMID 1..15 isolation.

#ifndef PHX_TLB_POLICY_H
#define PHX_TLB_POLICY_H

#include <stdint.h>

namespace phxtlb {

struct MutateDecision {
    bool flushNow;
    bool deferred;
    bool coalesced;
};

static inline MutateDecision onPteMutate(bool deferEnabled,
                                         bool hwBound,
                                         bool suspended,
                                         bool &tlbDirty) {
    MutateDecision d{false, false, false};
    if (!hwBound || suspended) {
        // Unbound or suspended contexts are always flushed when next bound/resumed.
        tlbDirty = false;
        return d;
    }
    if (!deferEnabled) {
        tlbDirty = false;
        d.flushNow = true;
        return d;
    }
    if (tlbDirty) {
        d.coalesced = true;
    } else {
        tlbDirty = true;
        d.deferred = true;
    }
    return d;
}

static inline bool onGpuSubmit(bool hwBound, bool justBound, bool &tlbDirty) {
    if (!hwBound) {
        tlbDirty = false;
        return false;
    }
    if (justBound) {
        // vmBindTryLocked() already programmed CTX_BASE and executed vmFlushTlb(vmid).
        tlbDirty = false;
        return false;
    }
    if (tlbDirty) {
        tlbDirty = false;
        return true;
    }
    return false;
}

static inline void onVmidFlushOrReset(bool &tlbDirty) {
    tlbDirty = false;
}

// Clamp GFXOFF re-allow delay (ms) safely for battery (10 ms) vs AC (30 ms).
static inline uint32_t clampGfxoffDelayMs(int reqMs) {
    if (reqMs < 5)
        return 5u;
    if (reqMs > 500)
        return 500u;
    return static_cast<uint32_t>(reqMs);
}

// Build 85: Event-driven delayed GFXOFF release timer decision.
// Avoids waiting up to 250 ms for the coarse pmStep() poll after a brief GfxGuard
// (e.g. deferred TLB flush on submit) while bounding retries under sustained heavy GPU load
// so benchmarks/gaming incur zero background timer churn.
enum GfxoffTimerAction : uint8_t {
    kGfxoffDone     = 0u,
    kGfxoffAllowNow = 1u,
    kGfxoffRearm    = 2u,
};

struct GfxoffTimerDecision {
    GfxoffTimerAction action;
    uint32_t rearmMs;
    uint8_t nextRetries;
};

static inline GfxoffTimerDecision gfxoffTimerStep(bool enabled,
                                                  bool fastEnabled,
                                                  bool pgOn,
                                                  bool alreadyAllowed,
                                                  bool canRunNow,
                                                  int gfxRef,
                                                  bool queueBusy,
                                                  uint64_t nowNs,
                                                  uint64_t lastUseNs,
                                                  int reqDelayMs,
                                                  uint8_t retries,
                                                  uint8_t maxRetries) {
    if (!enabled || !fastEnabled || !pgOn || alreadyAllowed || !canRunNow || gfxRef > 0) {
        return GfxoffTimerDecision{kGfxoffDone, 0u, 0u};
    }
    const uint32_t delayMs = clampGfxoffDelayMs(reqDelayMs);
    const uint64_t delayNs = static_cast<uint64_t>(delayMs) * 1000000ull;

    if (queueBusy) {
        if (retries < maxRetries) {
            return GfxoffTimerDecision{kGfxoffRearm, delayMs, static_cast<uint8_t>(retries + 1u)};
        }
        return GfxoffTimerDecision{kGfxoffDone, 0u, 0u};
    }

    const uint64_t elapsedNs = (nowNs > lastUseNs) ? (nowNs - lastUseNs) : 0ull;
    if (elapsedNs >= delayNs) {
        return GfxoffTimerDecision{kGfxoffAllowNow, 0u, 0u};
    }
    if (retries < maxRetries) {
        const uint64_t remNs = delayNs - elapsedNs;
        uint32_t remMs = static_cast<uint32_t>((remNs + 999999ull) / 1000000ull);
        if (remMs < 1u) remMs = 1u;
        if (remMs > delayMs) remMs = delayMs;
        return GfxoffTimerDecision{kGfxoffRearm, remMs, static_cast<uint8_t>(retries + 1u)};
    }
    return GfxoffTimerDecision{kGfxoffDone, 0u, 0u};
}

} // namespace phxtlb

#endif // PHX_TLB_POLICY_H
