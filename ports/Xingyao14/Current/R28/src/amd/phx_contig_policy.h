// Pure C++ Latency-Guarded 64 KiB..256 KiB Contiguous BO Policy (PhxBringup Build 84).
// Zero kernel headers: compiled both inside PhxBringup.kext and under host ASan+UBSan
// (test_phx_contig_policy_unit.cpp).
//
// Activates real GFX11 AMDGPU_PTE_FRAG (64 KiB..256 KiB L1 TLB fragments) for hot
// slab/shader/buffer BOs while strictly capping default contiguous requests <= 256 KiB
// (1 MiB hard ceiling) and enforcing a 2 ms exponential circuit-breaker (30s -> 60s ->
// 120s -> 240s -> 300s max) so fragmented RAM never stalls desktop or app launch.
#ifndef PHX_CONTIG_POLICY_H
#define PHX_CONTIG_POLICY_H

#include <stdint.h>

namespace phxvm {

static constexpr uint64_t kContigMinBytes         = 65536ull;         // 64 KiB (16 pages = AMDGPU_PTE_FRAG=4 floor)
static constexpr uint64_t kContigAlignBytes       = 65536ull;         // 64 KiB physical alignment
static constexpr uint32_t kContigDefaultMaxKb     = 256u;             // 256 KiB (AMDGPU_PTE_FRAG=6; avoids 512K compaction stalls)
static constexpr uint32_t kContigHardMaxKb        = 1024u;            // 1 MiB hard safety ceiling (never multi-MB!)
static constexpr uint64_t kContigSlowThreshNs     = 2000000ull;       // 2.0 ms latency trip threshold
static constexpr uint64_t kContigBackoffNs        = 30000000000ull;   // 30 s initial cooldown after slow/failed alloc
static constexpr uint64_t kContigMaxBackoffNs     = 300000000000ull;  // 300 s (5 min) exponential backoff ceiling

static inline uint64_t contigClampedMaxBytes(uint32_t maxKb) {
    if (maxKb < 64u)
        return 0ull;
    if (maxKb > kContigHardMaxKb)
        maxKb = kContigHardMaxKb;
    return static_cast<uint64_t>(maxKb) << 10;
}

static inline uint64_t contigBackoffDurationNs(uint32_t streakAfterTrip) {
    uint64_t dur = kContigBackoffNs;
    const uint32_t shifts = (streakAfterTrip > 1u) ? ((streakAfterTrip - 1u > 4u) ? 4u : (streakAfterTrip - 1u)) : 0u;
    for (uint32_t i = 0u; i < shifts; ++i) {
        if (dur >= kContigMaxBackoffNs / 2ull) {
            return kContigMaxBackoffNs;
        }
        dur <<= 1;
    }
    return (dur > kContigMaxBackoffNs) ? kContigMaxBackoffNs : dur;
}

// Returns true iff `doBoAlloc()` should attempt a 64 KiB-aligned physically contiguous
// allocation for `size` bytes at `nowNs`.
static inline bool shouldTryContigBo(bool contigEnabled,
                                     bool fragEnabled,
                                     uint64_t size,
                                     uint32_t maxKb,
                                     uint64_t nowNs,
                                     uint64_t backoffUntilNs) {
    if (!contigEnabled || !fragEnabled)
        return false;
    const uint64_t maxBytes = contigClampedMaxBytes(maxKb);
    if (maxBytes < kContigMinBytes)
        return false;
    if (size < kContigMinBytes || size > maxBytes)
        return false;
    // Require exact 64 KiB multiple so every page of the BO participates in AMDGPU_PTE_FRAG >= 4.
    if ((size & (kContigMinBytes - 1ull)) != 0ull)
        return false;
    if (backoffUntilNs != 0ull && nowNs < backoffUntilNs)
        return false;
    return true;
}

struct ContigDecision {
    bool     tripBreaker;
    uint64_t nextBackoffUntilNs;
    uint64_t elapsedUs;
    uint32_t nextStreak;
};

// Evaluates the outcome of a contiguous allocation attempt. Any allocation failure OR
// latency exceeding kContigSlowThreshNs (2.0 ms) immediately trips an exponential
// cooldown (30s -> 60s -> 120s -> 240s -> 300s max); a fast success resets the streak.
static inline ContigDecision evaluateContigAttempt(bool succeeded,
                                                   uint64_t elapsedNs,
                                                   uint64_t nowNs,
                                                   uint32_t priorStreak = 0u) {
    const uint64_t elapsedUs = elapsedNs / 1000ull;
    const bool trip = (!succeeded) || (elapsedNs > kContigSlowThreshNs);
    if (!trip) {
        return { false, 0ull, elapsedUs, 0u };
    }
    const uint32_t nextStreak = (priorStreak < 16u) ? (priorStreak + 1u) : 16u;
    const uint64_t dur = contigBackoffDurationNs(nextStreak);
    return { true, nowNs + dur, elapsedUs, nextStreak };
}

} // namespace phxvm

#endif // PHX_CONTIG_POLICY_H
