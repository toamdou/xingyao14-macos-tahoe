// phx_smu_pm.h: the GFX clock policy PhxBringup applies through the SMU 13.0.4 mailbox (debug.phx_pm_*), as pure
// functions so tests/test_phx_smu_pm.cpp can drive them without hardware.
//
//   range:    the floor/ceiling the owner asked for (0 = the PMFW's own DpmClocks_t MinGfxClk / MaxGfxClk), clamped
//             into the PMFW's range, floor <= ceiling (Linux smu_v13_0_4_set_soft_freq_limited_range refuses the rest)
//   governor: an ondemand step on SoftMaxGfxClk. Busy at or above `up` %: the ceiling at once. Below: the cap that would
//             hold the load at `target` %, rounded up to 100 MHz, falling at most `stepDown` MHz per tick so a short
//             lull does not drop the clock to the floor.
#pragma once

namespace phxpm {

struct Range {
    int lo, hi;
};

inline Range clampRange(int reqMin, int reqMax, int dpmMin, int dpmMax) {
    int lo = reqMin > 0 ? reqMin : dpmMin, hi = reqMax > 0 ? reqMax : dpmMax;
    lo = lo < dpmMin ? dpmMin : lo > dpmMax ? dpmMax : lo;
    hi = hi < lo ? lo : hi > dpmMax ? dpmMax : hi;
    return Range{lo, hi};
}

// cap: the SoftMax in force (0 = none yet, start from the ceiling); busy: GfxActivity in %
inline int governorStep(int cap, int busy, Range r, int up, int target, int stepDown) {
    if (cap <= 0 || cap > r.hi)
        cap = r.hi;
    if (cap < r.lo)
        cap = r.lo;
    if (busy < 0)
        busy = 0;
    int want;
    if (busy >= up) {
        want = r.hi;
    } else {
        if (target < 10)
            target = 10;
        want = (cap * busy / target + 99) / 100 * 100;
        const int floor = cap - (stepDown > 0 ? stepDown : 100);
        if (want < floor)
            want = floor;
    }
    return want < r.lo ? r.lo : want > r.hi ? r.hi : want;
}

// Event-driven GPU Race-to-Idle policy (Build 77 + Build 85 desktop anti-oscillation, debug.phx_pm_mode == 3):
//   - On high GPU busy (busy >= upBusy), submission burst with meaningful GPU work
//     (subDelta >= burstSubs && busy >= minBurstBusy), or extreme cold-start burst
//     (subDelta >= 3*burstSubs when minBurstBusy > 0): instantly unclamp SoftMax to
//     burstRange.hi (e.g. 2700 MHz) so heavy frames finish fast and return to GFXOFF sooner.
//   - 60 Hz active desktop compositing (busy 20..36%, 40..60 IBs/250ms) stays calmly at
//     idleRange.hi instead of oscillating 2700 -> 1200 MHz every 500 ms.
//   - On quiet/zero-submit lull (subDelta == 0 && busy < 25): swiftly drop toward idleRange.hi
//     (2x stepDown per fast tick) so Battery desktop idles quietly at low clocks + GFXOFF.
inline int raceStepEx(int cap,
                      int busy,
                      unsigned int subDelta,
                      Range idleRange,
                      Range burstRange,
                      int upBusy,
                      unsigned int burstSubs,
                      int stepDown,
                      int minBurstBusy,
                      bool *boostedOut = nullptr,
                      bool *droppedOut = nullptr) {
    if (boostedOut) *boostedOut = false;
    if (droppedOut) *droppedOut = false;
    if (burstRange.hi < burstRange.lo)
        burstRange.hi = burstRange.lo;
    if (idleRange.hi < burstRange.lo)
        idleRange.hi = burstRange.lo;
    if (idleRange.hi > burstRange.hi)
        idleRange.hi = burstRange.hi;
    if (cap <= 0 || cap > burstRange.hi)
        cap = idleRange.hi;
    if (cap < burstRange.lo)
        cap = burstRange.lo;
    if (busy < 0)
        busy = 0;
    if (upBusy < 10)
        upBusy = 10;
    if (burstSubs < 1u)
        burstSubs = 1u;
    if (minBurstBusy < 0)
        minBurstBusy = 0;
    if (minBurstBusy > upBusy)
        minBurstBusy = upBusy;
    const int sd = (stepDown > 0) ? stepDown : 300;
    const unsigned int hardBurstSubs =
        (burstSubs <= (~0u / 3u)) ? (burstSubs * 3u) : ~0u;

    const bool burstHit = (minBurstBusy <= 0)
                              ? (subDelta >= burstSubs)
                              : ((subDelta >= burstSubs && busy >= minBurstBusy) ||
                                 (subDelta >= hardBurstSubs));

    int want = cap;
    if (burstHit || busy >= upBusy) {
        want = burstRange.hi;
        if (want > cap && boostedOut)
            *boostedOut = true;
    } else if (subDelta == 0u && busy < 25) {
        if (cap > idleRange.hi) {
            want = cap - sd * 2;
            if (want < idleRange.hi)
                want = idleRange.hi;
            if (droppedOut)
                *droppedOut = true;
        } else {
            want = idleRange.hi;
        }
    } else if (cap > idleRange.hi) {
        want = cap - sd;
        if (want < idleRange.hi)
            want = idleRange.hi;
        if (want < cap && droppedOut)
            *droppedOut = true;
    } else {
        want = idleRange.hi;
    }

    if (want < burstRange.lo) want = burstRange.lo;
    if (want > burstRange.hi) want = burstRange.hi;
    return want;
}

inline int raceStep(int cap,
                    int busy,
                    unsigned int subDelta,
                    Range idleRange,
                    Range burstRange,
                    int upBusy,
                    unsigned int burstSubs,
                    int stepDown,
                    bool *boostedOut = nullptr,
                    bool *droppedOut = nullptr) {
    return raceStepEx(cap, busy, subDelta, idleRange, burstRange, upBusy,
                      burstSubs, stepDown, /*minBurstBusy=*/0, boostedOut, droppedOut);
}

}  // namespace phxpm
