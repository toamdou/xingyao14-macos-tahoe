// Pure C/C++ DCN 3.1.4 eDP Hardware DRR / ProMotion Policy (PhxAccel / PhxAMDFB).
// Zero kernel dependencies — compiled directly in both PhxAccel.kext and ASan+UBSan host unit tests.
#ifndef PHX_DRR_POLICY_H
#define PHX_DRR_POLICY_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
namespace phxdrr {
#endif

// Verified AMD DCN 3.1.4 OTG0 DRR register dword offsets (dcn_3_1_4_offset.h / Linux 6.17):
//   OTG0_OTG_V_TOTAL         = 0x4fef  (base native V_TOTAL - 1; NEVER mutated by DRR)
//   OTG0_OTG_V_TOTAL_MIN     = 0x4ff0  ([14:0] min V_TOTAL - 1)
//   OTG0_OTG_V_TOTAL_MAX     = 0x4ff1  ([14:0] max V_TOTAL - 1)
//   OTG0_OTG_V_TOTAL_CONTROL = 0x4ff3  (bit 0=MIN_SEL, bit 1=MAX_SEL, bit 17=V_TOTAL_MIN_MASK)
//   OTG0_OTG_CONTROL         = 0x5001  (bit 0=OTG_MASTER_EN)
//   OTG0_OTG_MASTER_UPDATE_LOCK = 0x504a (double-buffered VBLANK latch)
static const uint32_t kRegOtg0VTotal        = 0x4fefu;
static const uint32_t kRegOtg0VTotalMin     = 0x4ff0u;
static const uint32_t kRegOtg0VTotalMax     = 0x4ff1u;
static const uint32_t kRegOtg0VTotalControl = 0x4ff3u;
static const uint32_t kRegOtg0Control       = 0x5001u;
static const uint32_t kRegOtg0MasterLock    = 0x504au;

// Linux amdgpu optc31_set_drr active mask: MIN_SEL(1) | MAX_SEL(2) | SET_V_TOTAL_MIN_MASK(0x2 << 16)
static const uint32_t kDrrCtrlActive       = 0x00020003u;
static const uint32_t kDrrCtrlOff          = 0x00000000u;
static const uint32_t kMaxHwVTotal         = 0x7fffu; // 15-bit hardware V_TOTAL counter limit
static const uint32_t kDefaultDrrIdleHz    = 48u;     // BOE TL140ADXP24-0 DisplayID 0x27 EDID floor
static const uint32_t kDefaultDrrIdleMs    = 1500u;   // static desktop idle hold before dropping to 48 Hz
static const uint32_t kMinDrrIdleMs        = 250u;
static const uint32_t kMaxDrrIdleMs        = 15000u;

typedef struct PhxDrrPlan {
    bool     valid;
    bool     drr_active;
    uint32_t target_mhz;
    uint32_t vtotal_lines;
    uint32_t vtotal_min_reg;
    uint32_t vtotal_max_reg;
    uint32_t vtotal_ctrl;
} PhxDrrPlan;

static inline PhxDrrPlan phx_drr_compute_plan(uint32_t native_mhz,
                                              uint32_t native_vtotal,
                                              uint32_t target_mhz,
                                              uint32_t min_panel_mhz,
                                              bool drr_enabled) {
    PhxDrrPlan p;
    p.valid          = false;
    p.drr_active     = false;
    p.target_mhz     = native_mhz;
    p.vtotal_lines   = native_vtotal;
    p.vtotal_min_reg = 0u;
    p.vtotal_max_reg = 0u;
    p.vtotal_ctrl    = kDrrCtrlOff;

    if (native_mhz < 48000u || native_mhz > 360000u ||
        native_vtotal < 400u || native_vtotal > kMaxHwVTotal) {
        return p;
    }
    if (min_panel_mhz < 24000u)
        min_panel_mhz = 48000u;
    if (min_panel_mhz > native_mhz)
        min_panel_mhz = native_mhz;

    const uint32_t base_reg = native_vtotal - 1u;
    p.valid          = true;
    p.vtotal_min_reg = base_reg;
    p.vtotal_max_reg = base_reg;

    if (!drr_enabled || target_mhz == 0u || target_mhz >= native_mhz) {
        return p;
    }

    uint32_t clamped_mhz = target_mhz;
    if (clamped_mhz < min_panel_mhz)
        clamped_mhz = min_panel_mhz;
    if (clamped_mhz > native_mhz)
        clamped_mhz = native_mhz;

    // Constant horizontal line rate (H_freq = PCLK / H_TOTAL): extend V_TOTAL proportionally.
    uint64_t vt64 = ((uint64_t)native_vtotal * (uint64_t)native_mhz + (uint64_t)(clamped_mhz / 2u))
                    / (uint64_t)clamped_mhz;
    const uint64_t max_safe_vt = (uint64_t)native_vtotal * 3ull;
    if (vt64 < native_vtotal)
        vt64 = native_vtotal;
    if (vt64 > max_safe_vt)
        vt64 = max_safe_vt;
    if (vt64 > (uint64_t)kMaxHwVTotal + 1ull)
        vt64 = (uint64_t)kMaxHwVTotal + 1ull;

    const uint32_t vt = (uint32_t)vt64;
    if (vt <= native_vtotal) {
        return p;
    }

    p.drr_active     = true;
    p.target_mhz     = clamped_mhz;
    p.vtotal_lines   = vt;
    p.vtotal_min_reg = vt - 1u;
    p.vtotal_max_reg = vt - 1u;
    p.vtotal_ctrl    = kDrrCtrlActive;
    return p;
}

static inline bool phx_drr_plan_equal(PhxDrrPlan a, PhxDrrPlan b) {
    return a.valid == b.valid &&
           a.drr_active == b.drr_active &&
           a.target_mhz == b.target_mhz &&
           a.vtotal_min_reg == b.vtotal_min_reg &&
           a.vtotal_max_reg == b.vtotal_max_reg &&
           a.vtotal_ctrl == b.vtotal_ctrl;
}

// In-kernel zero-mode-switch ProMotion state machine:
//   - drr_enabled == false     : always native timing (kDrrCtrlOff)
//   - override_hz > 0          : explicit manual hardware Hz (clamped to [min_panel_mhz, native_mhz])
//   - auto_enabled == true     : active flip -> mode_mhz (120 Hz), static >= idle_delay_ms -> min(mode_mhz, idle_hz)
//   - auto_enabled == false    : follows macOS CGDisplayMode refresh rate (mode_mhz)
static inline PhxDrrPlan phx_drr_auto_plan(uint32_t native_mhz,
                                           uint32_t native_vtotal,
                                           uint32_t mode_mhz,
                                           uint32_t min_panel_mhz,
                                           bool drr_enabled,
                                           bool auto_enabled,
                                           uint32_t override_hz,
                                           uint32_t idle_hz,
                                           uint32_t idle_delay_ms,
                                           uint64_t now_ns,
                                           uint64_t last_flip_ns) {
    if (!drr_enabled) {
        return phx_drr_compute_plan(native_mhz, native_vtotal, native_mhz, min_panel_mhz, false);
    }
    if (override_hz > 0u) {
        uint64_t ov_mhz = (uint64_t)override_hz * 1000ull;
        if (ov_mhz > 360000ull) ov_mhz = 360000ull;
        return phx_drr_compute_plan(native_mhz, native_vtotal, (uint32_t)ov_mhz, min_panel_mhz, true);
    }
    uint32_t target_mhz = (mode_mhz >= 24000u && mode_mhz <= 360000u) ? mode_mhz : native_mhz;
    if (auto_enabled && last_flip_ns > 0ull) {
        uint32_t delay_ms = idle_delay_ms;
        if (delay_ms < kMinDrrIdleMs) delay_ms = kMinDrrIdleMs;
        if (delay_ms > kMaxDrrIdleMs) delay_ms = kMaxDrrIdleMs;
        const uint64_t delay_ns = (uint64_t)delay_ms * 1000000ull;
        const uint64_t elapsed_ns = (now_ns > last_flip_ns) ? (now_ns - last_flip_ns) : 0ull;
        if (elapsed_ns >= delay_ns) {
            uint32_t ihz = (idle_hz >= 24u && idle_hz <= 360u) ? idle_hz : kDefaultDrrIdleHz;
            uint32_t idle_mhz = ihz * 1000u;
            if (idle_mhz < min_panel_mhz) idle_mhz = min_panel_mhz;
            if (idle_mhz < target_mhz) target_mhz = idle_mhz;
        }
    }
    return phx_drr_compute_plan(native_mhz, native_vtotal, target_mhz, min_panel_mhz, true);
}

static inline uint64_t phx_drr_frame_ns(uint32_t target_mhz) {
    if (target_mhz < 24000u || target_mhz > 360000u)
        return 16666667ull;
    return 1000000000000ull / (uint64_t)target_mhz;
}

// Accurate idle-drop transition detector (works in both 120 Hz -> 48 Hz AND 60 Hz -> 48 Hz modes,
// where drr_active is already true at 60 Hz active).
static inline bool phx_drr_is_idle_drop(bool had_prev,
                                        PhxDrrPlan prev_plan,
                                        PhxDrrPlan new_plan,
                                        uint32_t mode_mhz,
                                        bool auto_enabled,
                                        uint32_t override_hz) {
    if (!auto_enabled || override_hz != 0u || !new_plan.valid || !new_plan.drr_active)
        return false;
    const bool was_at_idle = had_prev && (prev_plan.target_mhz < mode_mhz);
    const bool now_at_idle = (new_plan.target_mhz < mode_mhz);
    return !was_at_idle && now_at_idle;
}

#ifdef __cplusplus
} // namespace phxdrr
#endif

#endif // PHX_DRR_POLICY_H
