#ifndef PHX_CLPC_POLICY_H
#define PHX_CLPC_POLICY_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// AMD Zen 4 (Phoenix) CPPC MSRs (AMD64 APM Vol. 2 / Linux arch/x86/include/asm/msr-index.h)
#define PHX_MSR_CPPC_CAP1   0xC00102B0u
#define PHX_MSR_CPPC_ENABLE 0xC00102B1u
#define PHX_MSR_CPPC_REQ    0xC00102B3u

// XNU urgency classes verified from macOS Tahoe 26.7.3 (25G342) _thread_get_urgency disassembly:
//   0 = THREAD_URGENCY_NONE (idle / null)
//   1 = THREAD_URGENCY_BACKGROUND (throttled background, pri <= 4)
//   2 = THREAD_URGENCY_NORMAL (arg1 = thread_qos 0..6, arg2 = task_qos 0..6)
//   3 = THREAD_URGENCY_REAL_TIME (WindowServer VSYNC, CoreAudio, HID; arg1=period, arg2=deadline)
//   4 = THREAD_URGENCY_LOWPRI (low priority, pri <= 4)
#define PHX_URG_NONE        0
#define PHX_URG_BACKGROUND  1
#define PHX_URG_NORMAL      2
#define PHX_URG_REAL_TIME   3
#define PHX_URG_LOWPRI      4

// XNU throughput/latency QoS tier values passed in _thread_get_urgency NORMAL (2) args.
// Empirically verified on live Tahoe 26.7.3 (25G342) via Stage 1 telemetry + _xcpm_qos_table_hsw_ult
// (rank table @ 0xffffff8000c7f460 = [5, 0, 6, 7, 8, 9, 10, 0]):
//   LOWER non-zero tier = HIGHER performance; HIGHER tier = MORE power-saving!
//   0 = UNSPECIFIED   (XCPM rank 5 -> NORMAL)
//   1 = TIER_0        (XCPM rank 0 -> HIGHEST non-RT / Foreground app)
//   2 = TIER_1        (XCPM rank 6 -> Interactive / Default; FG when task tier == TIER_0)
//   3 = TIER_2        (XCPM rank 7 -> UTILITY)
//   4 = TIER_3        (XCPM rank 8 -> LOW UTILITY)
//   5 = TIER_4        (XCPM rank 9 -> BACKGROUND)
//   6 = TIER_5        (XCPM rank 10 -> MAINTENANCE / MAX POWERSAVE)
#define PHX_QOS_TIER_UNSPECIFIED 0u
#define PHX_QOS_TIER_0           1u
#define PHX_QOS_TIER_1           2u
#define PHX_QOS_TIER_2           3u
#define PHX_QOS_TIER_3           4u
#define PHX_QOS_TIER_4           5u
#define PHX_QOS_TIER_5           6u

typedef enum PhxClpcTier {
    PHX_CLPC_TIER_IDLE = 0,
    PHX_CLPC_TIER_RT   = 1,
    PHX_CLPC_TIER_FG   = 2,
    PHX_CLPC_TIER_NORM = 3,
    PHX_CLPC_TIER_UTIL = 4,
    PHX_CLPC_TIER_BG   = 5,
    PHX_CLPC_TIER_COUNT = 6
} PhxClpcTier;

typedef struct PhxClpcCaps {
    uint8_t lowest;
    uint8_t lnl;      // lowest nonlinear perf
    uint8_t nominal;
    uint8_t highest;  // per-core preferred-core ceiling (196..232 on R7 7840HS)
} PhxClpcCaps;

typedef struct PhxClpcProfile {
    int epp_rt_ac;
    int epp_fg_ac;
    int epp_norm_ac;
    int epp_util_ac;
    int epp_bg_ac;

    int epp_rt_dc;
    int epp_fg_dc;
    int epp_norm_dc;
    int epp_util_dc;
    int epp_bg_dc;

    int idle_epp_ac;   // -1 = skip WRMSR on idle (0-WRMSR wake-to-same-tier), 0..255 = write idle EPP
    int idle_epp_dc;   // -1 = skip WRMSR on idle, 0..255 = write idle EPP

    // Background max_perf cap mode:
    //   0 = off (all tiers can reach own highest)
    //   1 = Battery BG capped to own nominal (145 on R7 7840HS — Apple E-core efficiency envelope)
    //   2 = AC + Battery BG capped to own nominal
    //   3 = Battery BG + UTIL capped to own nominal
    int bg_cap_mode;

    // NORMAL urgency QoS resolution:
    //   0 = thread_qos only
    //   1 = thread_qos, fallback to task_qos when thread_qos == UNSPECIFIED (0)
    //   2 = Apple XCPM max(rank[thread_qos], rank[task_qos])
    int use_task_qos;

    // v22.5.0 / v22.6.0: Optional Battery Zen 4 V/f efficiency ceilings (0 = uncapped highest;
    // >0 = Battery max_perf ceiling clamped to [nominal, highest], e.g. FG=168 (~4.3 GHz),
    // NORM=145 (3.8 GHz nominal)). On Battery, FG ALWAYS uses min_perf=lowest(16) so cores
    // left at FG under idle_epp_dc=-1 drop immediately to 400 MHz when idle even when uncapped.
    // AC and REAL_TIME are NEVER capped.
    int dc_max_perf_fg;
    int dc_max_perf_norm;

    // v22.7.0: Optional Virtual E-Core Battery BG/UTIL max_perf ceiling (0 = use standard
    // nominal/bg_cap_mode; >0 = clamped to [lnl, nominal], e.g. 96..112 ~2.5-2.9 GHz low-voltage
    // Zen 4 efficiency envelope). Applied ONLY on Battery, ONLY on designated Virtual E-Cores,
    // and ONLY for BG/UTIL tiers (AC, RT, FG, and NORM are NEVER capped by ecore_max_perf).
    int ecore_max_perf;
} PhxClpcProfile;

typedef struct PhxClpcDecision {
    bool should_write;
    uint64_t req_msr;
    uint8_t max_perf;
    uint8_t min_perf;
    uint8_t epp;
    PhxClpcTier tier;
} PhxClpcDecision;

// v22.6.0 White-Mac Race-to-Idle default profile:
//   - AC      : RT=0, FG=32, NORM=96, UTIL=176, BG=224, idle=-1 (uncapped)
//   - Battery : RT=16, FG=48 (uncapped, min=lowest), NORM=128 (uncapped, min=lowest),
//               UTIL=176, BG=192 (nominal-capped, avoids 2.1 GHz iconservices/QuickLook crawl),
//               idle=-1 (0-WRMSR idle invariant)
#define PHX_CLPC_DEFAULT_PROFILE_INIT \
    { 0, 32, 96, 176, 224, 16, 48, 128, 176, 192, -1, -1, 1, 2, 0, 0, 0 }

static inline PhxClpcProfile phx_clpc_default_profile(void) {
    const PhxClpcProfile p = PHX_CLPC_DEFAULT_PROFILE_INIT;
    return p;
}

static inline PhxClpcCaps phx_clpc_parse_cap1(uint64_t cap1) {
    PhxClpcCaps c;
    c.lowest  = (uint8_t)(cap1 & 0xFFu);
    c.lnl     = (uint8_t)((cap1 >> 8) & 0xFFu);
    c.nominal = (uint8_t)((cap1 >> 16) & 0xFFu);
    c.highest = (uint8_t)((cap1 >> 24) & 0xFFu);
    return c;
}

static inline bool phx_clpc_caps_valid(const PhxClpcCaps *c) {
    if (!c)
        return false;
    if (c->lowest == 0u || c->highest == 0u)
        return false;
    if (c->lowest > c->highest)
        return false;
    if (c->lnl > c->highest)
        return false;
    if (c->nominal > c->highest)
        return false;
    return true;
}

static inline uint8_t phx_clpc_clamp_u8(int v, uint8_t lo, uint8_t hi) {
    if (v < (int)lo)
        return lo;
    if (v > (int)hi)
        return hi;
    return (uint8_t)v;
}

static inline PhxClpcTier phx_clpc_classify(int urgency, uint64_t arg1, uint64_t arg2, int use_task_qos) {
    switch (urgency) {
    case PHX_URG_NONE:
        return PHX_CLPC_TIER_IDLE;
    case PHX_URG_REAL_TIME:
        return PHX_CLPC_TIER_RT;
    case PHX_URG_BACKGROUND:
    case PHX_URG_LOWPRI:
        return PHX_CLPC_TIER_BG;
    case PHX_URG_NORMAL: {
        // arg1 = thread throughput/latency tier (0=unspec, 1=TIER_0 fastest .. 6=TIER_5 slowest)
        // arg2 = task   throughput/latency tier (0=unspec, 1=TIER_0 fg app .. 6=TIER_5 bg clamp)
        const uint8_t tq = (uint8_t)(arg1 & 7u);
        const uint8_t pq = (uint8_t)(arg2 & 7u);
        if (use_task_qos == 2) {
            // Exact Tahoe 25G342 _xcpm_urgency clamp table @ 0xffffff8000c7f460: [5,0,6,7,8,9,10,0]
            // Larger rank = stronger power-saving clamp.
            static const uint8_t kXcpmRank[8] = { 5u, 0u, 6u, 7u, 8u, 9u, 10u, 5u };
            const uint8_t rt = kXcpmRank[tq];
            const uint8_t rp = kXcpmRank[pq];
            const uint8_t eff = (rp > rt) ? rp : rt;
            if (eff == 0u)
                return PHX_CLPC_TIER_FG;
            if (eff <= 6u)
                return PHX_CLPC_TIER_NORM;
            if (eff <= 8u)
                return PHX_CLPC_TIER_UTIL;
            return PHX_CLPC_TIER_BG;
        }
        // Explicit low-tier background/maintenance always stays throttled
        if (tq == PHX_QOS_TIER_4 || tq == PHX_QOS_TIER_5 ||
            (use_task_qos == 1 && (pq == PHX_QOS_TIER_4 || pq == PHX_QOS_TIER_5)))
            return PHX_CLPC_TIER_BG;
        // Utility tiers (TIER_2 / TIER_3)
        if (tq == PHX_QOS_TIER_2 || tq == PHX_QOS_TIER_3 ||
            (use_task_qos == 1 && (pq == PHX_QOS_TIER_2 || pq == PHX_QOS_TIER_3)))
            return PHX_CLPC_TIER_UTIL;
        // Foreground TIER_0 thread, or TIER_1/UNSPEC thread inside a TIER_0 foreground app task
        if (tq == PHX_QOS_TIER_0 || (use_task_qos == 1 && pq == PHX_QOS_TIER_0))
            return PHX_CLPC_TIER_FG;
        return PHX_CLPC_TIER_NORM;
    }
    default:
        return PHX_CLPC_TIER_NORM;
    }
}

static inline uint64_t phx_clpc_pack_req(uint8_t max_perf, uint8_t min_perf, uint8_t epp) {
    // desired_perf (bits 23:16) = 0 -> AMD CPPC active/autonomous hardware mode
    return (uint64_t)max_perf |
           ((uint64_t)min_perf << 8) |
           ((uint64_t)epp << 24);
}

// v22.2.1: Neutral BIOS-safe CPPC request applied once across all cores before Deep Idle
// (S0i3) entry so no core enters sleep or runs early wake (onActive/onWake/PhxBringup)
// pinned at min_perf=lowest(400MHz), epp=224/248 while gIdleSleepHold suspends CLPC updates.
static inline bool phx_clpc_sleep_neutral_req(const PhxClpcCaps *caps,
                                              bool is_ac,
                                              uint64_t *req_out) {
    if (!phx_clpc_caps_valid(caps) || !req_out)
        return false;
    const uint8_t lowest  = caps->lowest;
    const uint8_t highest = caps->highest;
    const uint8_t lnl     = (caps->lnl >= lowest && caps->lnl <= highest) ? caps->lnl : lowest;
    const uint8_t epp     = is_ac ? 128u : 192u;
    *req_out = phx_clpc_pack_req(highest, lnl, epp);
    return true;
}

static inline PhxClpcDecision phx_clpc_decide_ex(const PhxClpcCaps *caps,
                                                 const PhxClpcProfile *prof,
                                                 bool is_ac,
                                                 bool is_ecore,
                                                 int urgency,
                                                 uint64_t arg1,
                                                 uint64_t arg2) {
    PhxClpcDecision d;
    d.should_write = false;
    d.req_msr      = 0u;
    d.max_perf     = 0u;
    d.min_perf     = 0u;
    d.epp          = 0u;
    d.tier         = phx_clpc_classify(urgency, arg1, arg2, prof ? prof->use_task_qos : 1);

    if (!phx_clpc_caps_valid(caps) || !prof)
        return d;

    const uint8_t lowest  = caps->lowest;
    const uint8_t highest = caps->highest;
    const uint8_t lnl     = (caps->lnl >= lowest && caps->lnl <= highest) ? caps->lnl : lowest;
    const uint8_t nominal = (caps->nominal >= lowest && caps->nominal <= highest) ? caps->nominal : highest;

    int raw_epp = 128;
    uint8_t max_p = highest;
    uint8_t min_p = lnl;

    switch (d.tier) {
    case PHX_CLPC_TIER_IDLE: {
        const int ie = is_ac ? prof->idle_epp_ac : prof->idle_epp_dc;
        if (ie < 0)
            return d; // skip WRMSR on idle
        raw_epp = ie;
        max_p   = highest;
        min_p   = lowest;
        break;
    }
    case PHX_CLPC_TIER_RT:
        raw_epp = is_ac ? prof->epp_rt_ac : prof->epp_rt_dc;
        max_p   = highest;
        min_p   = lnl;
        break;
    case PHX_CLPC_TIER_FG:
        raw_epp = is_ac ? prof->epp_fg_ac : prof->epp_fg_dc;
        max_p   = (!is_ac && prof->dc_max_perf_fg > 0)
                      ? phx_clpc_clamp_u8(prof->dc_max_perf_fg, nominal, highest)
                      : highest;
        // v22.6.0: Battery FG ALWAYS uses min_perf=lowest (400 MHz) so cores left at FG under
        // idle_epp_dc=-1 (0-WRMSR idle invariant) drop cleanly to 400 MHz & CC6 between bursts,
        // while keeping full uncapped 5.1 GHz Race-to-Idle sprint when active.
        min_p   = is_ac ? lnl : lowest;
        break;
    case PHX_CLPC_TIER_NORM:
        raw_epp = is_ac ? prof->epp_norm_ac : prof->epp_norm_dc;
        max_p   = (!is_ac && prof->dc_max_perf_norm > 0)
                      ? phx_clpc_clamp_u8(prof->dc_max_perf_norm, nominal, highest)
                      : highest;
        min_p   = is_ac ? lnl : lowest;
        break;
    case PHX_CLPC_TIER_UTIL:
        raw_epp = is_ac ? prof->epp_util_ac : prof->epp_util_dc;
        if (!is_ac && is_ecore && prof->ecore_max_perf > 0)
            max_p = phx_clpc_clamp_u8(prof->ecore_max_perf, lnl, nominal);
        else
            max_p = (!is_ac && prof->bg_cap_mode >= 3) ? nominal : highest;
        min_p   = lowest;
        break;
    case PHX_CLPC_TIER_BG:
    default:
        raw_epp = is_ac ? prof->epp_bg_ac : prof->epp_bg_dc;
        if (!is_ac && is_ecore && prof->ecore_max_perf > 0)
            max_p = phx_clpc_clamp_u8(prof->ecore_max_perf, lnl, nominal);
        else if ((!is_ac && prof->bg_cap_mode >= 1) || (is_ac && prof->bg_cap_mode == 2))
            max_p = nominal;
        else
            max_p = highest;
        min_p = lowest;
        break;
    }

    // Hard hardware safety clamps: lowest <= min_p <= max_p <= highest
    if (max_p > highest) max_p = highest;
    if (max_p < lowest)  max_p = lowest;
    if (min_p < lowest)  min_p = lowest;
    if (min_p > max_p)   min_p = max_p;

    d.should_write = true;
    d.max_perf     = max_p;
    d.min_perf     = min_p;
    d.epp          = phx_clpc_clamp_u8(raw_epp, 0u, 255u);
    d.req_msr      = phx_clpc_pack_req(d.max_perf, d.min_perf, d.epp);
    return d;
}

static inline PhxClpcDecision phx_clpc_decide(const PhxClpcCaps *caps,
                                              const PhxClpcProfile *prof,
                                              bool is_ac,
                                              int urgency,
                                              uint64_t arg1,
                                              uint64_t arg2) {
    return phx_clpc_decide_ex(caps, prof, is_ac, false, urgency, arg1, arg2);
}

// Per-CPU RT C-state guard for amdPmMachineIdle (prevents 120Hz WindowServer / CoreAudio
// CC6 exit-latency micro-stutter on Battery without hurting 3.7W long-idle residency).
//   rt_cstate_mode == 0: disabled
//   rt_cstate_mode == 1: if THIS core's last non-idle tier was RT and recent idle < 2000 us -> cap C3 to C2
//   rt_cstate_mode == 2: if THIS core's last non-idle tier was RT and recent idle < 2000 us -> force C1 HLT
//   rt_cstate_mode == 3: if global active_rt_threads != 0 -> cap C3 to C2
static inline bool phx_clpc_idle_rt_guard(int rt_cstate_mode,
                                          uint8_t last_run_tier,
                                          uint32_t last_idle_us,
                                          int rt_active_global,
                                          bool *force_c1_out) {
    if (force_c1_out)
        *force_c1_out = false;
    if (rt_cstate_mode <= 0)
        return false;
    if (rt_cstate_mode == 1)
        return (last_run_tier == (uint8_t)PHX_CLPC_TIER_RT) && (last_idle_us < 2000u);
    if (rt_cstate_mode == 2) {
        if ((last_run_tier == (uint8_t)PHX_CLPC_TIER_RT) && (last_idle_us < 2000u)) {
            if (force_c1_out)
                *force_c1_out = true;
            return true;
        }
        return false;
    }
    if (rt_cstate_mode == 3)
        return (rt_active_global != 0);
    return false;
}

// v22.3.0: Asymmetric CPPC WRMSR down-rate-limit / hysteresis (Apple XCPM & AMD SMU 1ms epoch).
// Up-boosts (lower EPP or higher max_perf) ALWAYS write immediately (0 us latency), while
// down-drops (higher EPP and <= max_perf) are coalesced within `hold_tsc` (default 1500 us)
// so sub-millisecond FG <-> NORM <-> FG lock/IPC bounces avoid serializing WRMSRs & SMU FIFO churn.
typedef enum PhxClpcWriteAction {
    PHX_CLPC_WRITE_SKIP_SAME = 0,
    PHX_CLPC_WRITE_SKIP_HYST = 1,
    PHX_CLPC_WRITE_NOW       = 2
} PhxClpcWriteAction;

static inline PhxClpcWriteAction phx_clpc_should_write_msr(uint64_t cur_req,
                                                           uint64_t new_req,
                                                           uint64_t now_tsc,
                                                           uint64_t last_wr_tsc,
                                                           uint64_t hold_tsc) {
    if (new_req == cur_req)
        return PHX_CLPC_WRITE_SKIP_SAME;
    if (cur_req == ~0ull || hold_tsc == 0ull || last_wr_tsc == 0ull || now_tsc < last_wr_tsc)
        return PHX_CLPC_WRITE_NOW;
    const uint8_t cur_max = (uint8_t)(cur_req & 0xFFu);
    const uint8_t cur_epp = (uint8_t)((cur_req >> 24) & 0xFFu);
    const uint8_t new_max = (uint8_t)(new_req & 0xFFu);
    const uint8_t new_epp = (uint8_t)((new_req >> 24) & 0xFFu);
    // Up-boost: strictly lower EPP (more performance bias) OR strictly higher performance cap
    if (new_epp < cur_epp || new_max > cur_max)
        return PHX_CLPC_WRITE_NOW;
    if ((now_tsc - last_wr_tsc) >= hold_tsc)
        return PHX_CLPC_WRITE_NOW;
    return PHX_CLPC_WRITE_SKIP_HYST;
}

// Preferred-core & SMT-free CPU selection for XNU _machine_choose_processor (pmDispatch + 0xB8).
// Exploits per-core CPPC preferred-core variance (e.g. R7 7840HS highest 196..232 across 8 cores)
// while avoiding SMT sibling collision, preserving L2 cache warmth within `margin`, (v22.3.0)
// packing Battery light wakeups onto shallow-idle (non-CC6) clean cores, and (v22.4.0) packing
// Battery BG/UTIL wakeups onto an already-awake non-RT/non-FG physical core's SMT sibling when
// all clean idle cores are in deep CC6 (EAS-style core-wake avoidance).
typedef struct PhxClpcCpuView {
    uint8_t highest;
    uint8_t online;
    uint8_t idle;
    uint8_t in_c3;
    uint8_t cur_tier; // v22.4.0: PhxClpcTier currently running on this CPU
} PhxClpcCpuView;

typedef enum PhxClpcChooseReason {
    PHX_CHOOSE_FALLBACK       = 0,
    PHX_CHOOSE_WARM_PREFERRED = 1,
    PHX_CHOOSE_GOLDEN_IDLE    = 2,
    PHX_CHOOSE_SMT_SPILL      = 3,
    PHX_CHOOSE_CC6_PACK       = 4,
    PHX_CHOOSE_BG_SMT_PACK    = 5,
    PHX_CHOOSE_ECORE_PACK     = 6
} PhxClpcChooseReason;

typedef struct PhxClpcChooseResult {
    int cpu;
    uint8_t reason;
} PhxClpcChooseResult;

static inline bool phx_clpc_sibling_is_idle(int cpu, int lo, int hi, const PhxClpcCpuView *cpus) {
    const int sib = cpu ^ 1;
    if (sib < lo || sib > hi)
        return true;
    if (!cpus[sib].online)
        return true;
    return cpus[sib].idle != 0u;
}

static inline bool phx_clpc_core_is_shallow_idle(int cpu, int lo, int hi, const PhxClpcCpuView *cpus) {
    if (cpus[cpu].in_c3 != 0u)
        return false;
    const int sib = cpu ^ 1;
    if (sib >= lo && sib <= hi && cpus[sib].online && cpus[sib].in_c3 != 0u)
        return false;
    return true;
}

static inline bool phx_clpc_tier_is_bg_like(uint8_t tier) {
    return tier == (uint8_t)PHX_CLPC_TIER_BG || tier == (uint8_t)PHX_CLPC_TIER_UTIL;
}

static inline bool phx_clpc_tier_is_fg_or_rt(uint8_t tier) {
    return tier == (uint8_t)PHX_CLPC_TIER_RT || tier == (uint8_t)PHX_CLPC_TIER_FG;
}

// v22.7.0: Compute logical-CPU bitmask for the Software-Defined Virtual E-Core Cluster
// (7P+1E / 6P+2E on 8-core Ryzen 7 7840HS) by selecting the `ecore_cnt` physical cores
// (even/odd SMT pairs) with the LOWEST CPPC `highest` silicon rank (tie-break: higher
// physical core ID so Core 5 [10,11 hi=196] is E0 and Core 0 [0,1 hi=202] is E1).
// Never designates more than half of the valid physical cores as E-Cores.
static inline uint32_t phx_clpc_compute_ecore_mask(const uint8_t *highest_per_cpu,
                                                   int max_cpus,
                                                   int ecore_cnt) {
    if (!highest_per_cpu || max_cpus < 2 || ecore_cnt <= 0)
        return 0u;
    if (max_cpus > 32)
        max_cpus = 32;
    const int nphys = max_cpus / 2;
    uint8_t phys_hi[16];
    int valid_phys = 0;
    for (int p = 0; p < nphys; p++) {
        const uint8_t h0 = highest_per_cpu[p * 2];
        const uint8_t h1 = highest_per_cpu[p * 2 + 1];
        const uint8_t h = (h0 > 0u) ? h0 : h1;
        phys_hi[p] = h;
        if (h > 0u)
            valid_phys++;
    }
    if (valid_phys < 2)
        return 0u;
    int want = ecore_cnt;
    if (want > valid_phys / 2)
        want = valid_phys / 2;
    uint32_t mask = 0u;
    uint16_t picked = 0u;
    for (int k = 0; k < want; k++) {
        int best_p = -1;
        uint8_t best_h = 255u;
        for (int p = 0; p < nphys; p++) {
            if (phys_hi[p] == 0u || (picked & (1u << p)) != 0u)
                continue;
            if (best_p < 0 || phys_hi[p] < best_h ||
                (phys_hi[p] == best_h && p > best_p)) {
                best_p = p;
                best_h = phys_hi[p];
            }
        }
        if (best_p < 0)
            break;
        picked |= (uint16_t)(1u << best_p);
        mask |= (1u << (best_p * 2)) | (1u << (best_p * 2 + 1));
    }
    return mask;
}

static inline bool phx_clpc_is_ecore(int cpu, uint32_t ecore_mask) {
    return (cpu >= 0 && cpu < 32) && ((ecore_mask & (1u << cpu)) != 0u);
}

// v22.4.0: True when `cpu` is an idle SMT sibling on an already-awake physical core whose active
// sibling is NOT running latency-sensitive RT or FG work (so co-scheduling a BG/UTIL thread
// avoids waking a deep-CC6 core without introducing UI/audio jitter).
static inline bool phx_clpc_sibling_allows_bg_pack(int cpu, int lo, int hi, const PhxClpcCpuView *cpus) {
    if (cpus[cpu].in_c3 != 0u)
        return false;
    const int sib = cpu ^ 1;
    if (sib < lo || sib > hi)
        return false;
    if (!cpus[sib].online || cpus[sib].idle != 0u || cpus[sib].in_c3 != 0u)
        return false;
    const uint8_t st = cpus[sib].cur_tier;
    if (st == (uint8_t)PHX_CLPC_TIER_RT || st == (uint8_t)PHX_CLPC_TIER_FG)
        return false;
    return true;
}

static inline PhxClpcChooseResult phx_clpc_choose_cpu_v3(int start_cpu,
                                                         int end_cpu,
                                                         int preferred_cpu,
                                                         int margin,
                                                         bool pack_cc6,
                                                         bool pack_bg_smt,
                                                         uint8_t pref_last_tier,
                                                         uint32_t ecore_mask,
                                                         const PhxClpcCpuView *cpus,
                                                         int max_cpus) {
    PhxClpcChooseResult r;
    r.cpu = -1;
    r.reason = (uint8_t)PHX_CHOOSE_FALLBACK;
    if (!cpus || max_cpus <= 0)
        return r;

    const int lo = (start_cpu < 0) ? 0 : start_cpu;
    const int hi = (end_cpu >= max_cpus) ? (max_cpus - 1) : end_cpu;
    if (lo > hi)
        return r;
    if (margin < 0)
        margin = 0;

    // v22.7.0 Software-Defined Virtual E-Core Cluster (Battery BG/UTIL strict caging):
    // Route Battery BG/UTIL wakeups into the lowest-ranked 1-2 physical cores (e.g. Core 5
    // [10,11] / Core 0 [0,1]) so Golden P-Cores stay completely untouched in deep CC6.
    // Priority inside ecore_mask:
    //   1. Clean shallow-idle E-Core (0 CC6 wake, 0 SMT collision)
    //   2. Awake non-RT/FG E-Core SMT sibling (0 CC6 wake)
    //   3. Clean deep-CC6 E-Core (wakes only an E-Core, keeps all P-Cores in CC6)
    //   4. Any idle E-Core SMT sibling whose active sibling is NOT RT/FG
    //   5. Spill cleanly to standard v2 P-Core selection ONLY if all E-Cores are busy.
    if (ecore_mask != 0u && phx_clpc_tier_is_bg_like(pref_last_tier)) {
        int e_shallow = -1; uint8_t e_shallow_hi = 255u;
        int e_smt     = -1; uint8_t e_smt_hi     = 255u;
        int e_cc6     = -1; uint8_t e_cc6_hi     = 255u;
        for (int c = lo; c <= hi; c++) {
            if (!phx_clpc_is_ecore(c, ecore_mask))
                continue;
            if (!cpus[c].online || !cpus[c].idle || cpus[c].highest == 0u)
                continue;
            const uint8_t h = cpus[c].highest;
            if (phx_clpc_sibling_is_idle(c, lo, hi, cpus)) {
                if (phx_clpc_core_is_shallow_idle(c, lo, hi, cpus)) {
                    if (e_shallow < 0 || c == preferred_cpu ||
                        (e_shallow != preferred_cpu &&
                         (h < e_shallow_hi || (h == e_shallow_hi && ((c & 1) == 0) && ((e_shallow & 1) != 0))))) {
                        e_shallow = c;
                        e_shallow_hi = h;
                    }
                } else {
                    if (e_cc6 < 0 || c == preferred_cpu ||
                        (e_cc6 != preferred_cpu &&
                         (h < e_cc6_hi || (h == e_cc6_hi && ((c & 1) == 0) && ((e_cc6 & 1) != 0))))) {
                        e_cc6 = c;
                        e_cc6_hi = h;
                    }
                }
            } else {
                const int sib = c ^ 1;
                const bool sib_rt_fg = (sib >= lo && sib <= hi && cpus[sib].online &&
                                        phx_clpc_tier_is_fg_or_rt(cpus[sib].cur_tier));
                if (!sib_rt_fg) {
                    if (e_smt < 0 || c == preferred_cpu ||
                        (e_smt != preferred_cpu && h < e_smt_hi)) {
                        e_smt = c;
                        e_smt_hi = h;
                    }
                }
            }
        }
        if (e_shallow >= 0) {
            r.cpu = e_shallow;
            r.reason = (uint8_t)PHX_CHOOSE_ECORE_PACK;
            return r;
        }
        if (e_smt >= 0 && pack_bg_smt) {
            r.cpu = e_smt;
            r.reason = (uint8_t)PHX_CHOOSE_ECORE_PACK;
            return r;
        }
        if (e_cc6 >= 0) {
            r.cpu = e_cc6;
            r.reason = (uint8_t)PHX_CHOOSE_ECORE_PACK;
            return r;
        }
        if (e_smt >= 0) {
            r.cpu = e_smt;
            r.reason = (uint8_t)PHX_CHOOSE_ECORE_PACK;
            return r;
        }
    }

    // v22.7.0 P-Core fast-path for RT/FG: when Virtual E-Cores are active, keep RT/FG on
    // clean P-Cores first so foreground UI/audio never contends with caged background work.
    const bool prefer_pcore = (ecore_mask != 0u) && phx_clpc_tier_is_fg_or_rt(pref_last_tier);

    int best_clean_cpu = -1;
    uint8_t best_clean_hi = 0u;
    int best_shallow_cpu = -1;
    uint8_t best_shallow_hi = 0u;
    int best_smt_cpu = -1;
    uint8_t best_smt_hi = 0u;
    int best_bg_smt_cpu = -1;
    uint8_t best_bg_smt_hi = 255u;

    int best_p_clean_cpu = -1;
    uint8_t best_p_clean_hi = 0u;
    int best_p_shallow_cpu = -1;
    uint8_t best_p_shallow_hi = 0u;

    const bool allow_bg_smt = pack_bg_smt && phx_clpc_tier_is_bg_like(pref_last_tier);

    for (int c = lo; c <= hi; c++) {
        if (!cpus[c].online || !cpus[c].idle || cpus[c].highest == 0u)
            continue;
        const uint8_t h = cpus[c].highest;
        const bool is_p = !phx_clpc_is_ecore(c, ecore_mask);
        if (phx_clpc_sibling_is_idle(c, lo, hi, cpus)) {
            if (best_clean_cpu < 0 || h > best_clean_hi ||
                (h == best_clean_hi && ((c & 1) == 0) && ((best_clean_cpu & 1) != 0)) ||
                (h == best_clean_hi && ((c & 1) == (best_clean_cpu & 1)) && c == preferred_cpu)) {
                best_clean_cpu = c;
                best_clean_hi  = h;
            }
            if (prefer_pcore && is_p) {
                if (best_p_clean_cpu < 0 || h > best_p_clean_hi ||
                    (h == best_p_clean_hi && ((c & 1) == 0) && ((best_p_clean_cpu & 1) != 0)) ||
                    (h == best_p_clean_hi && ((c & 1) == (best_p_clean_cpu & 1)) && c == preferred_cpu)) {
                    best_p_clean_cpu = c;
                    best_p_clean_hi  = h;
                }
            }
            if (pack_cc6 && phx_clpc_core_is_shallow_idle(c, lo, hi, cpus)) {
                if (best_shallow_cpu < 0 || h > best_shallow_hi ||
                    (h == best_shallow_hi && ((c & 1) == 0) && ((best_shallow_cpu & 1) != 0)) ||
                    (h == best_shallow_hi && ((c & 1) == (best_shallow_cpu & 1)) && c == preferred_cpu)) {
                    best_shallow_cpu = c;
                    best_shallow_hi  = h;
                }
                if (prefer_pcore && is_p) {
                    if (best_p_shallow_cpu < 0 || h > best_p_shallow_hi ||
                        (h == best_p_shallow_hi && ((c & 1) == 0) && ((best_p_shallow_cpu & 1) != 0)) ||
                        (h == best_p_shallow_hi && ((c & 1) == (best_p_shallow_cpu & 1)) && c == preferred_cpu)) {
                        best_p_shallow_cpu = c;
                        best_p_shallow_hi  = h;
                    }
                }
            }
        } else {
            if (best_smt_cpu < 0 || h > best_smt_hi ||
                (h == best_smt_hi && c == preferred_cpu)) {
                best_smt_cpu = c;
                best_smt_hi  = h;
            }
            if (allow_bg_smt && phx_clpc_sibling_allows_bg_pack(c, lo, hi, cpus)) {
                if (best_bg_smt_cpu < 0 || c == preferred_cpu ||
                    (best_bg_smt_cpu != preferred_cpu && h < best_bg_smt_hi)) {
                    best_bg_smt_cpu = c;
                    best_bg_smt_hi  = h;
                }
            }
        }
    }

    // For RT/FG when Virtual E-Cores are active, steer onto P-Core candidates if any P-Core is clean.
    if (prefer_pcore && best_p_clean_cpu >= 0) {
        best_clean_cpu = best_p_clean_cpu;
        best_clean_hi  = best_p_clean_hi;
        if (best_p_shallow_cpu >= 0) {
            best_shallow_cpu = best_p_shallow_cpu;
            best_shallow_hi  = best_p_shallow_hi;
        } else {
            best_shallow_cpu = -1;
            best_shallow_hi  = 0u;
        }
    }

    const bool pref_valid = (preferred_cpu >= lo && preferred_cpu <= hi &&
                             cpus[preferred_cpu].online && cpus[preferred_cpu].idle &&
                             cpus[preferred_cpu].highest > 0u &&
                             (!prefer_pcore || best_p_clean_cpu < 0 || !phx_clpc_is_ecore(preferred_cpu, ecore_mask)));

    if (pack_cc6 && best_shallow_cpu >= 0) {
        if (pref_valid && phx_clpc_sibling_is_idle(preferred_cpu, lo, hi, cpus) &&
            phx_clpc_core_is_shallow_idle(preferred_cpu, lo, hi, cpus) &&
            ((int)cpus[preferred_cpu].highest + margin >= (int)best_shallow_hi)) {
            r.cpu = preferred_cpu;
            r.reason = (uint8_t)PHX_CHOOSE_WARM_PREFERRED;
            return r;
        }
        const bool saved_cc6 =
            (best_clean_cpu >= 0 && !phx_clpc_core_is_shallow_idle(best_clean_cpu, lo, hi, cpus)) ||
            (pref_valid && !phx_clpc_core_is_shallow_idle(preferred_cpu, lo, hi, cpus));
        r.cpu = best_shallow_cpu;
        r.reason = (uint8_t)(saved_cc6 ? PHX_CHOOSE_CC6_PACK : PHX_CHOOSE_GOLDEN_IDLE);
        return r;
    }

    // v22.4.0: When every remaining clean idle core is in deep CC6 and we are waking a Battery
    // BG/UTIL thread, pack it onto an already-awake non-RT/non-FG core's SMT sibling instead
    // of waking a sleeping CC6 physical core.
    if (allow_bg_smt && best_bg_smt_cpu >= 0 && best_shallow_cpu < 0 &&
        best_clean_cpu >= 0 && !phx_clpc_core_is_shallow_idle(best_clean_cpu, lo, hi, cpus)) {
        r.cpu = best_bg_smt_cpu;
        r.reason = (uint8_t)PHX_CHOOSE_BG_SMT_PACK;
        return r;
    }

    if (best_clean_cpu >= 0) {
        if (pref_valid && phx_clpc_sibling_is_idle(preferred_cpu, lo, hi, cpus) &&
            ((int)cpus[preferred_cpu].highest + margin >= (int)best_clean_hi)) {
            r.cpu = preferred_cpu;
            r.reason = (uint8_t)PHX_CHOOSE_WARM_PREFERRED;
            return r;
        }
        r.cpu = best_clean_cpu;
        r.reason = (uint8_t)PHX_CHOOSE_GOLDEN_IDLE;
        return r;
    }

    if (best_smt_cpu >= 0) {
        if (pref_valid && ((int)cpus[preferred_cpu].highest + margin >= (int)best_smt_hi)) {
            r.cpu = preferred_cpu;
            r.reason = (uint8_t)PHX_CHOOSE_WARM_PREFERRED;
            return r;
        }
        r.cpu = best_smt_cpu;
        r.reason = (uint8_t)PHX_CHOOSE_SMT_SPILL;
        return r;
    }

    return r;
}

static inline PhxClpcChooseResult phx_clpc_choose_cpu_v2(int start_cpu,
                                                         int end_cpu,
                                                         int preferred_cpu,
                                                         int margin,
                                                         bool pack_cc6,
                                                         bool pack_bg_smt,
                                                         uint8_t pref_last_tier,
                                                         const PhxClpcCpuView *cpus,
                                                         int max_cpus) {
    return phx_clpc_choose_cpu_v3(start_cpu, end_cpu, preferred_cpu, margin,
                                  pack_cc6, pack_bg_smt, pref_last_tier, 0u,
                                  cpus, max_cpus);
}

static inline PhxClpcChooseResult phx_clpc_choose_cpu_ex(int start_cpu,
                                                         int end_cpu,
                                                         int preferred_cpu,
                                                         int margin,
                                                         bool pack_cc6,
                                                         const PhxClpcCpuView *cpus,
                                                         int max_cpus) {
    return phx_clpc_choose_cpu_v2(start_cpu, end_cpu, preferred_cpu, margin, pack_cc6,
                                  false, (uint8_t)PHX_CLPC_TIER_NORM, cpus, max_cpus);
}

static inline PhxClpcChooseResult phx_clpc_choose_cpu(int start_cpu,
                                                      int end_cpu,
                                                      int preferred_cpu,
                                                      int margin,
                                                      const PhxClpcCpuView *cpus,
                                                      int max_cpus) {
    return phx_clpc_choose_cpu_ex(start_cpu, end_cpu, preferred_cpu, margin, false, cpus, max_cpus);
}

// v22.2.0 / v22.6.0: Adaptive CC6 entry threshold for Battery desktop idle (amdPmMachineIdle mode=3).
// On Battery during calm non-RT idle streaks, lowers c3_min_us from base (400 us) down
// toward floor (default 160 us, near Zen 4 CC6 break-even) so desktop cores enter deep
// CC6 right after Race-to-Idle bursts complete instead of lingering in shallow C2, while
// keeping AC and Real-Time (WindowServer VSYNC / CoreAudio) 100% guarded at base_min_us.
static inline uint32_t phx_clpc_adaptive_c3_min_us(bool adapt_en,
                                                   bool is_ac,
                                                   uint32_t base_min_us,
                                                   uint32_t floor_us,
                                                   uint8_t last_run_tier,
                                                   uint32_t last_idle_us,
                                                   uint32_t busy_burst_us,
                                                   uint8_t quiet_streak) {
    if (base_min_us == 0u)
        base_min_us = 400u;
    if (!adapt_en || is_ac)
        return base_min_us;
    if (floor_us < 120u)
        floor_us = 120u;
    if (floor_us > base_min_us)
        floor_us = base_min_us;
    if (last_run_tier == (uint8_t)PHX_CLPC_TIER_RT)
        return base_min_us;

    const bool calm_tier = (last_run_tier == (uint8_t)PHX_CLPC_TIER_BG) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_UTIL) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_IDLE) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_NORM && busy_burst_us < 1500u) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_FG && busy_burst_us < 600u);
    if (quiet_streak >= 2u && calm_tier)
        return floor_us;
    // v22.6.0: Once a heavier non-RT burst finishes and the core has stayed genuinely idle for
    // >= 3 consecutive >=140 us sleeps, drop straight to CC6 floor instead of lingering in C2.
    if (quiet_streak >= 3u)
        return floor_us;
    if (quiet_streak >= 1u && last_idle_us >= 220u && calm_tier)
        return (base_min_us + floor_us) >> 1;
    return base_min_us;
}

// v22.2.0: Thermal & sustained-Battery-duty closed-loop adjustment on top of phx_clpc_decide().
// Pure lock-free arithmetic (zero MMIO/SMN inside IF=0 scheduler hot path); therm_temp_c is fed
// lazily via sysctl debug.phxs0ix_clpc_therm_c (0 = disabled/unknown). RT tier is NEVER capped.
static inline void phx_clpc_thermal_adjust(const PhxClpcCaps *caps,
                                           bool is_ac,
                                           int therm_temp_c,
                                           uint32_t busy_burst_us,
                                           PhxClpcDecision *dec) {
    if (!dec || !dec->should_write || !phx_clpc_caps_valid(caps))
        return;
    if (dec->tier == PHX_CLPC_TIER_RT || dec->tier == PHX_CLPC_TIER_IDLE)
        return;

    const uint8_t lowest  = caps->lowest;
    const uint8_t highest = caps->highest;
    const uint8_t lnl     = (caps->lnl >= lowest && caps->lnl <= highest) ? caps->lnl : lowest;
    const uint8_t nominal = (caps->nominal >= lowest && caps->nominal <= highest) ? caps->nominal : highest;

    int epp = (int)dec->epp;
    uint8_t max_p = dec->max_perf;
    uint8_t min_p = dec->min_perf;

    if (therm_temp_c >= 75) {
        if (therm_temp_c < 85) {
            if (dec->tier == PHX_CLPC_TIER_BG || dec->tier == PHX_CLPC_TIER_UTIL) {
                epp += 16;
                if (dec->tier == PHX_CLPC_TIER_BG && max_p > nominal)
                    max_p = nominal;
            }
        } else {
            if (dec->tier == PHX_CLPC_TIER_BG) {
                epp += 24;
                const uint8_t cap_bg = (therm_temp_c >= 92) ? lnl : nominal;
                if (max_p > cap_bg)
                    max_p = cap_bg;
            } else if (dec->tier == PHX_CLPC_TIER_UTIL) {
                epp += 24;
                if (max_p > nominal)
                    max_p = nominal;
            } else if (dec->tier == PHX_CLPC_TIER_NORM) {
                epp += 16;
                if (max_p > nominal) {
                    const uint32_t over = (uint32_t)(therm_temp_c - 84);
                    const uint32_t drop = over * 12u;
                    const uint32_t span = (uint32_t)(max_p - nominal);
                    max_p = (drop >= span) ? nominal : (uint8_t)(max_p - drop);
                }
            } else if (dec->tier == PHX_CLPC_TIER_FG && therm_temp_c >= 90) {
                epp += 16;
            }
        }
    }

    // v22.6.0: Sustained non-FG Battery CPU burn (>=60 ms continuous busy burst): gently nudge
    // NORM EPP to smooth sustained Battery power spikes while leaving all <60 ms interactive
    // UI/icon/app-launch bursts completely unpenalized (White-Mac Race-to-Idle).
    if (!is_ac && dec->tier == PHX_CLPC_TIER_NORM && busy_burst_us >= 60000u) {
        if (epp < 248) {
            epp += 16;
            if (epp > 248)
                epp = 248;
        }
    }

    // Re-enforce hard hardware safety clamps: lowest <= min_p <= max_p <= highest
    if (max_p > highest) max_p = highest;
    if (max_p < lowest)  max_p = lowest;
    if (min_p < lowest)  min_p = lowest;
    if (min_p > max_p)   min_p = max_p;

    dec->max_perf = max_p;
    dec->min_perf = min_p;
    dec->epp      = phx_clpc_clamp_u8(epp, 0u, 255u);
    dec->req_msr  = phx_clpc_pack_req(dec->max_perf, dec->min_perf, dec->epp);
}

#ifdef __cplusplus
}
#endif

#endif // PHX_CLPC_POLICY_H
