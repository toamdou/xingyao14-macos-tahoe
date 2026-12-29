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
} PhxClpcProfile;

typedef struct PhxClpcDecision {
    bool should_write;
    uint64_t req_msr;
    uint8_t max_perf;
    uint8_t min_perf;
    uint8_t epp;
    PhxClpcTier tier;
} PhxClpcDecision;

#define PHX_CLPC_DEFAULT_PROFILE_INIT \
    { 0, 32, 96, 176, 224, 32, 64, 168, 216, 248, -1, 248, 1, 2 }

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

static inline PhxClpcDecision phx_clpc_decide(const PhxClpcCaps *caps,
                                              const PhxClpcProfile *prof,
                                              bool is_ac,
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
        max_p   = highest;
        min_p   = lnl;
        break;
    case PHX_CLPC_TIER_NORM:
        raw_epp = is_ac ? prof->epp_norm_ac : prof->epp_norm_dc;
        max_p   = highest;
        min_p   = is_ac ? lnl : lowest;
        break;
    case PHX_CLPC_TIER_UTIL:
        raw_epp = is_ac ? prof->epp_util_ac : prof->epp_util_dc;
        max_p   = (!is_ac && prof->bg_cap_mode >= 3) ? nominal : highest;
        min_p   = lowest;
        break;
    case PHX_CLPC_TIER_BG:
    default:
        raw_epp = is_ac ? prof->epp_bg_ac : prof->epp_bg_dc;
        if ((!is_ac && prof->bg_cap_mode >= 1) || (is_ac && prof->bg_cap_mode == 2))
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

// Preferred-core & SMT-free CPU selection for XNU _machine_choose_processor (pmDispatch + 0xB8).
// Exploits per-core CPPC preferred-core variance (e.g. R7 7840HS highest 196..232 across 8 cores)
// while avoiding SMT sibling collision and preserving L2 cache warmth within `margin`.
typedef struct PhxClpcCpuView {
    uint8_t highest;
    uint8_t online;
    uint8_t idle;
    uint8_t pad;
} PhxClpcCpuView;

typedef enum PhxClpcChooseReason {
    PHX_CHOOSE_FALLBACK       = 0,
    PHX_CHOOSE_WARM_PREFERRED = 1,
    PHX_CHOOSE_GOLDEN_IDLE    = 2,
    PHX_CHOOSE_SMT_SPILL      = 3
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

static inline PhxClpcChooseResult phx_clpc_choose_cpu(int start_cpu,
                                                      int end_cpu,
                                                      int preferred_cpu,
                                                      int margin,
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

    int best_clean_cpu = -1;
    uint8_t best_clean_hi = 0u;
    int best_smt_cpu = -1;
    uint8_t best_smt_hi = 0u;

    for (int c = lo; c <= hi; c++) {
        if (!cpus[c].online || !cpus[c].idle || cpus[c].highest == 0u)
            continue;
        const uint8_t h = cpus[c].highest;
        if (phx_clpc_sibling_is_idle(c, lo, hi, cpus)) {
            if (best_clean_cpu < 0 || h > best_clean_hi ||
                (h == best_clean_hi && ((c & 1) == 0) && ((best_clean_cpu & 1) != 0)) ||
                (h == best_clean_hi && ((c & 1) == (best_clean_cpu & 1)) && c == preferred_cpu)) {
                best_clean_cpu = c;
                best_clean_hi  = h;
            }
        } else {
            if (best_smt_cpu < 0 || h > best_smt_hi ||
                (h == best_smt_hi && c == preferred_cpu)) {
                best_smt_cpu = c;
                best_smt_hi  = h;
            }
        }
    }

    const bool pref_valid = (preferred_cpu >= lo && preferred_cpu <= hi &&
                             cpus[preferred_cpu].online && cpus[preferred_cpu].idle &&
                             cpus[preferred_cpu].highest > 0u);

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

// v22.2.0: Adaptive CC6 entry threshold for Battery desktop idle (amdPmMachineIdle mode=3).
// On Battery during calm non-RT/non-FG idle streaks, lowers c3_min_us from base (400 us) down
// toward floor (default 160 us, near Zen 4 CC6 break-even) so 120 Hz desktop cores enter deep
// CC6 instead of lingering in shallow C2, while keeping AC and interactive FG/RT bursts snappy.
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
    if (last_run_tier == (uint8_t)PHX_CLPC_TIER_FG && busy_burst_us >= 1500u)
        return base_min_us;

    const bool calm_tier = (last_run_tier == (uint8_t)PHX_CLPC_TIER_BG) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_UTIL) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_IDLE) ||
                           (last_run_tier == (uint8_t)PHX_CLPC_TIER_NORM && busy_burst_us < 600u);
    if (quiet_streak >= 2u && calm_tier)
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

    // Sustained non-FG Battery CPU burn (>8ms continuous busy burst): gently nudge NORM EPP
    // to smooth battery power spikes without penalizing short interactive bursts.
    if (!is_ac && dec->tier == PHX_CLPC_TIER_NORM && busy_burst_us >= 8000u) {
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
