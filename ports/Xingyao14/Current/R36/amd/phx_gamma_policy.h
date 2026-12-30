// Pure C/C++ AMD DCN 3.1.4 MPCC0 Output Gamma (OGAM) Hardware LUT Policy.
// 100% integer / fixed-point (zero FPU/SSE instructions) — safe in both XNU kexts
// and host ASan+UBSan unit tests.
//
// Verified against upstream Linux amdgpu:
//   - drivers/gpu/drm/amd/include/asic_reg/dcn/dcn_3_1_4_offset.h (SEG3 base 0x9000)
//   - drivers/gpu/drm/amd/include/asic_reg/dcn/dcn_3_1_4_sh_mask.h
//   - drivers/gpu/drm/amd/display/dc/mpc/dcn30/dcn30_mpc.c
//   - drivers/gpu/drm/amd/display/dc/basics/custom_float.c
#ifndef PHX_GAMMA_POLICY_H
#define PHX_GAMMA_POLICY_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
namespace phxgamma {
#endif

// DCN 3.1.4 SEG3 (0x9000) MPCC0 + MPCC_OGAM0 dword register offsets:
static const uint32_t kRegMpcc0MemPwrCtrl  = 0x9000u + 0x000cu; // 0x900c
static const uint32_t kRegOgam0Control     = 0x9000u + 0x0100u; // 0x9100
static const uint32_t kRegOgam0LutIndex    = 0x9000u + 0x0101u; // 0x9101
static const uint32_t kRegOgam0LutData     = 0x9000u + 0x0102u; // 0x9102
static const uint32_t kRegOgam0LutControl  = 0x9000u + 0x0103u; // 0x9103
static const uint32_t kRegOgam0RamABase    = 0x9000u + 0x0104u; // 0x9104..0x9126 (35 dwords)
static const uint32_t kRegOgam0RamBBase    = 0x9000u + 0x0127u; // 0x9127..0x9149 (35 dwords)
static const uint32_t kMinMmioDwords       = 0x9150u;

// MPCC0_MPCC_MEM_PWR_CTRL bits
static const uint32_t kMemPwrDisBit        = (1u << 2);         // MPCC_OGAM_MEM_PWR_DIS
static const uint32_t kMemPwrStateMask     = (3u << 8);         // MPCC_OGAM_MEM_PWR_STATE (0 = powered on)

// MPCC_OGAM0_MPCC_OGAM_CONTROL bits
static const uint32_t kOgamModeBypass      = 0u;
static const uint32_t kOgamModeRam         = 2u;
static const uint32_t kOgamSelectRamB      = (1u << 2);         // 0 = RAMA, 1 = RAMB
static const uint32_t kOgamModeCurShift    = 7u;
static const uint32_t kOgamModeCurMask     = 3u;
static const uint32_t kOgamSelectCurBit    = (1u << 9);

// MPCC_OGAM0_MPCC_OGAM_LUT_CONTROL bits
static const uint32_t kLutWriteMaskR       = 4u;
static const uint32_t kLutWriteMaskG       = 2u;
static const uint32_t kLutWriteMaskB       = 1u;
static const uint32_t kLutWriteMaskRGB     = 7u;
static const uint32_t kLutHostSelRamB      = (1u << 6);

// Bank-relative register offsets (identical for RAMA and RAMB):
static const uint32_t kBankStartCntlB      = 0x00u;
static const uint32_t kBankStartCntlG      = 0x01u;
static const uint32_t kBankStartCntlR      = 0x02u;
static const uint32_t kBankStartSlopeB     = 0x03u;
static const uint32_t kBankStartSlopeG     = 0x04u;
static const uint32_t kBankStartSlopeR     = 0x05u;
static const uint32_t kBankStartBaseB      = 0x06u;
static const uint32_t kBankStartBaseG      = 0x07u;
static const uint32_t kBankStartBaseR      = 0x08u;
static const uint32_t kBankEndCntl1B       = 0x09u;
static const uint32_t kBankEndCntl2B       = 0x0au;
static const uint32_t kBankEndCntl1G       = 0x0bu;
static const uint32_t kBankEndCntl2G       = 0x0cu;
static const uint32_t kBankEndCntl1R       = 0x0du;
static const uint32_t kBankEndCntl2R       = 0x0eu;
static const uint32_t kBankOffsetB         = 0x0fu;
static const uint32_t kBankOffsetG         = 0x10u;
static const uint32_t kBankOffsetR         = 0x11u;
static const uint32_t kBankRegion0_1       = 0x12u; // 17 registers: REGION_0_1 .. REGION_32_33
static const uint32_t kBankRegionRegCount  = 17u;

static const uint32_t kHwPoints            = 256u; // 1+2+4+8+16+32+64+128 + final endpoint = 256 LUT points
static const uint32_t kScaleUnity          = 65536u; // Q16 1.0 for IODisplay rgsc/ggsc/bgsc [0..65536]

// Convert unsigned Q16.16 fixed-point value (q16 / 65536.0) to AMD DCN custom float
// (6-bit exponent with bias 31, unsigned mant_bits in {10, 12}).
// Matches Linux dc/basics/custom_float.c bit-for-bit without any FPU/SSE instructions.
static inline uint32_t phx_gamma_q16_to_cfloat(uint32_t q16, uint32_t mant_bits) {
    if (q16 == 0u || (mant_bits != 10u && mant_bits != 12u)) {
        return 0u;
    }
    uint32_t msb = 31u - (uint32_t)__builtin_clz(q16);
    int32_t exp_val = 31 + ((int32_t)msb - 16);
    if (exp_val <= 0) {
        return 0u;
    }
    const uint32_t max_exp = 63u;
    if ((uint32_t)exp_val > max_exp) {
        return (max_exp << mant_bits) | ((1u << mant_bits) - 1u);
    }
    const uint32_t mant_mask = (1u << mant_bits) - 1u;
    uint32_t mant = 0u;
    if (msb >= mant_bits) {
        mant = (q16 >> (msb - mant_bits)) & mant_mask;
    } else {
        mant = (q16 << (mant_bits - msb)) & mant_mask;
    }
    return ((uint32_t)exp_val << mant_bits) | mant;
}

typedef struct PhxGammaPlan {
    bool     valid;
    bool     bypass;          // true = linear identity ramp -> set MPCC_OGAM_MODE = 0 (BYPASS)
    bool     rgb_equal;       // true = R==G==B (allows 1x RGB broadcast write instead of 3x)
    uint32_t start_x_c12;     // 2^-8 in 6e12m = 0x17000
    uint32_t end_x_c10;       // 2^0 = 1.0 in 6e10m = 0x7C00
    uint32_t start_base[3];   // [0]=R, [1]=G, [2]=B in 6e12m (value at x=0)
    uint32_t start_slope[3];  // [0]=R, [1]=G, [2]=B in 6e12m (linear slope over [0, 1/256])
    uint32_t end_base[3];     // [0]=R, [1]=G, [2]=B in 6e12m (value at x=1.0)
    uint32_t lut[3][kHwPoints]; // [channel][0..255] in 6e12m at x = (i+1)/256 for i=0..255
    uint32_t region_regs[kBankRegionRegCount];
    uint16_t end_q16[3];      // diagnostic [0..65535] endpoint per channel (R, G, B)
} PhxGammaPlan;

// Sample a normalized [0..65536] Q16 value from an 8-bit or 16-bit gamma channel array at
// input x = k / 256 (k in 0..256), using exact integer linear interpolation over [0 .. count-1].
static inline uint32_t phx_gamma_sample_channel_q16(const uint8_t *raw_bytes,
                                                    uint32_t ch_offset_entries,
                                                    uint32_t count,
                                                    uint32_t data_width,
                                                    uint32_t k_over_256) {
    if (!raw_bytes || count < 2u) return 0u;
    if (k_over_256 > 256u) k_over_256 = 256u;

    // Map x = k / 256 onto [0 .. count - 1]: pos_256 = k * (count - 1)
    const uint32_t pos_256 = k_over_256 * (count - 1u);
    const uint32_t idx0 = pos_256 >> 8;
    const uint32_t frac = pos_256 & 0xFFu;
    const uint32_t idx1 = (idx0 + 1u < count) ? (idx0 + 1u) : (count - 1u);

    uint32_t v0_q16 = 0u, v1_q16 = 0u;
    if (data_width == 8u) {
        const uint32_t s0 = raw_bytes[ch_offset_entries + idx0];
        const uint32_t s1 = raw_bytes[ch_offset_entries + idx1];
        // Map [0..255] -> [0..65536] exactly: (s * 65536 + 127) / 255
        v0_q16 = (s0 * 65536u + 127u) / 255u;
        v1_q16 = (s1 * 65536u + 127u) / 255u;
    } else {
        const uint16_t *u16 = (const uint16_t *)raw_bytes;
        const uint32_t s0 = u16[ch_offset_entries + idx0];
        const uint32_t s1 = u16[ch_offset_entries + idx1];
        // Map [0..65535] -> [0..65536]
        v0_q16 = (s0 == 65535u) ? 65536u : ((s0 * 65536u + 32767u) / 65535u);
        v1_q16 = (s1 == 65535u) ? 65536u : ((s1 * 65536u + 32767u) / 65535u);
    }

    if (frac == 0u || idx0 == idx1) return v0_q16;
    // Linear interpolate: (v0 * (256 - frac) + v1 * frac + 128) >> 8
    const uint64_t num = (uint64_t)v0_q16 * (uint64_t)(256u - frac) +
                         (uint64_t)v1_q16 * (uint64_t)frac + 128ull;
    uint32_t res = (uint32_t)(num >> 8);
    if (res > 65536u) res = 65536u;
    return res;
}

// Build a complete, hardware-ready DCN 3.1.4 MPCC_OGAM0 plan from macOS IOFramebuffer::setGammaTable args.
// Supports channelCount in {1, 3}, dataCount in [2 .. 1024], dataWidth in {8, 16}.
// Automatically detects linear identity ramps and emits bypass=true to save OGAM SRAM power.
static inline PhxGammaPlan phx_gamma_build_plan(uint32_t channel_count,
                                                uint32_t data_count,
                                                uint32_t data_width,
                                                const void *data) {
    PhxGammaPlan p;
    for (size_t i = 0; i < sizeof(p); ++i) ((uint8_t *)&p)[i] = 0;

    if (!data || (channel_count != 1u && channel_count != 3u) ||
        data_count < 2u || data_count > 1024u ||
        (data_width != 8u && data_width != 16u)) {
        return p;
    }

    const uint8_t *raw = (const uint8_t *)data;
    const uint32_t ch_off[3] = {
        0u,
        (channel_count == 3u) ? data_count : 0u,
        (channel_count == 3u) ? (data_count * 2u) : 0u
    };

    // Exact 1-to-1 8-region exponential PWL over [2^-8 .. 2^0]:
    //   r=0..7: num_segments = r (2^r segments), lut_offset = (1 << r) - 1
    //   Total points = 1 + 2 + 4 + 8 + 16 + 32 + 64 + 128 + 1 = 256 points (exact match for 0..255!)
    p.start_x_c12 = phx_gamma_q16_to_cfloat(256u, 12u);   // 2^-8 = 1/256 -> 0x17000
    p.end_x_c10   = phx_gamma_q16_to_cfloat(65536u, 10u); // 2^0  = 1.0   -> 0x7C00

    for (uint32_t pair = 0u; pair < 4u; ++pair) {
        const uint32_t r0 = pair * 2u;
        const uint32_t r1 = pair * 2u + 1u;
        const uint32_t off0 = (1u << r0) - 1u;
        const uint32_t off1 = (1u << r1) - 1u;
        p.region_regs[pair] = (off0 & 0x1FFu) |
                              ((r0 & 7u) << 12) |
                              ((off1 & 0x1FFu) << 16) |
                              ((r1 & 7u) << 28);
    }
    // Terminal region 8 offset = 255 (matches Linux dcn30_cm_common.c arr_curve_points[8].offset);
    // regions 9..33 stay 0 (unused beyond end_x = 1.0).
    p.region_regs[4] = 255u;

    bool is_identity = true;
    bool all_rgb_eq  = true;

    for (uint32_t ch = 0u; ch < 3u; ++ch) {
        const uint32_t y0 = phx_gamma_sample_channel_q16(raw, ch_off[ch], data_count, data_width, 0u);
        const uint32_t y1 = phx_gamma_sample_channel_q16(raw, ch_off[ch], data_count, data_width, 1u);
        p.start_base[ch] = phx_gamma_q16_to_cfloat(y0, 12u);
        // Linear slope over [0, 1/256]: max(0, y1 - y0) * 256 in Q16.16
        const uint32_t dy = (y1 > y0) ? (y1 - y0) : 0u;
        const uint32_t slope_q16 = (dy <= (UINT32_MAX >> 8)) ? (dy << 8) : UINT32_MAX;
        p.start_slope[ch] = phx_gamma_q16_to_cfloat(slope_q16, 12u);

        if (y0 > 128u) is_identity = false;

        uint32_t y_last = y0;
        for (uint32_t i = 0u; i < kHwPoints; ++i) {
            const uint32_t k = i + 1u; // 1..256
            const uint32_t y_q16 = phx_gamma_sample_channel_q16(raw, ch_off[ch], data_count, data_width, k);
            y_last = y_q16;
            const uint32_t cf = phx_gamma_q16_to_cfloat(y_q16, 12u);
            p.lut[ch][i] = cf;

            const uint32_t expected_q16 = k * 256u; // exact identity at x = k/256
            const uint32_t diff = (y_q16 > expected_q16) ? (y_q16 - expected_q16) : (expected_q16 - y_q16);
            if (diff > 160u) { // ~0.62 / 255 tolerance for 8-bit rounding
                is_identity = false;
            }
        }
        p.end_base[ch] = p.lut[ch][kHwPoints - 1u];
        p.end_q16[ch]  = (y_last >= 65535u) ? 65535u : (uint16_t)y_last;
    }

    for (uint32_t i = 0u; i < kHwPoints; ++i) {
        if (p.lut[0][i] != p.lut[1][i] || p.lut[0][i] != p.lut[2][i]) {
            all_rgb_eq = false;
            break;
        }
    }
    if (p.start_base[0] != p.start_base[1] || p.start_base[0] != p.start_base[2] ||
        p.start_slope[0] != p.start_slope[1] || p.start_slope[0] != p.start_slope[2]) {
        all_rgb_eq = false;
    }

    p.valid     = true;
    p.bypass    = is_identity;
    p.rgb_equal = all_rgb_eq;
    return p;
}

// Extract a normalized [0..65536] Q16 257-point base curve (x = 0/256 .. 256/256) per channel
// from macOS IOFramebuffer::setGammaTable args so it can be composed with IODisplay rgsc/ggsc/bgsc.
static inline bool phx_gamma_extract_base_q16(uint32_t channel_count,
                                              uint32_t data_count,
                                              uint32_t data_width,
                                              const void *data,
                                              uint32_t out_base_q16[3][kHwPoints + 1u]) {
    if (!data || !out_base_q16 || (channel_count != 1u && channel_count != 3u) ||
        data_count < 2u || data_count > 1024u ||
        (data_width != 8u && data_width != 16u)) {
        return false;
    }
    const uint8_t *raw = (const uint8_t *)data;
    const uint32_t ch_off[3] = {
        0u,
        (channel_count == 3u) ? data_count : 0u,
        (channel_count == 3u) ? (data_count * 2u) : 0u
    };
    for (uint32_t ch = 0u; ch < 3u; ++ch) {
        for (uint32_t k = 0u; k <= kHwPoints; ++k) {
            out_base_q16[ch][k] = phx_gamma_sample_channel_q16(raw, ch_off[ch], data_count, data_width, k);
        }
    }
    return true;
}

// Decode packed 0x00RRGGBB override (0 = unity 65536,65536,65536) into Q16 RGB channel scales.
static inline void phx_gamma_decode_rgb24(uint32_t rgb24, uint32_t out_q16[3]) {
    if (!out_q16) return;
    if (rgb24 == 0u) {
        out_q16[0] = kScaleUnity;
        out_q16[1] = kScaleUnity;
        out_q16[2] = kScaleUnity;
        return;
    }
    const uint32_t r = (rgb24 >> 16) & 0xFFu;
    const uint32_t g = (rgb24 >>  8) & 0xFFu;
    const uint32_t b =  rgb24        & 0xFFu;
    out_q16[0] = (r == 255u) ? kScaleUnity : ((r * kScaleUnity + 127u) / 255u);
    out_q16[1] = (g == 255u) ? kScaleUnity : ((g * kScaleUnity + 127u) / 255u);
    out_q16[2] = (b == 255u) ? kScaleUnity : ((b * kScaleUnity + 127u) / 255u);
}

// Build a hardware-ready DCN 3.1.4 MPCC_OGAM0 plan composing an optional base LUT (from setGammaTable)
// with per-channel Q16 RGB gain scales (from IODisplay rgsc/ggsc/bgsc or Night Shift / ColorSync).
// Pure integer arithmetic (zero FPU/SSE). Emits bypass=true automatically when the composed curve is identity.
static inline PhxGammaPlan phx_gamma_build_scale_plan(uint32_t r_scale_q16,
                                                      uint32_t g_scale_q16,
                                                      uint32_t b_scale_q16,
                                                      const uint32_t base_q16[3][kHwPoints + 1u],
                                                      bool has_base) {
    PhxGammaPlan p;
    for (size_t i = 0; i < sizeof(p); ++i) ((uint8_t *)&p)[i] = 0;

    uint32_t scales[3] = {
        (r_scale_q16 > kScaleUnity) ? kScaleUnity : r_scale_q16,
        (g_scale_q16 > kScaleUnity) ? kScaleUnity : g_scale_q16,
        (b_scale_q16 > kScaleUnity) ? kScaleUnity : b_scale_q16
    };

    p.start_x_c12 = phx_gamma_q16_to_cfloat(256u, 12u);   // 2^-8 = 1/256 -> 0x17000
    p.end_x_c10   = phx_gamma_q16_to_cfloat(65536u, 10u); // 2^0  = 1.0   -> 0x7C00

    for (uint32_t pair = 0u; pair < 4u; ++pair) {
        const uint32_t r0 = pair * 2u;
        const uint32_t r1 = pair * 2u + 1u;
        const uint32_t off0 = (1u << r0) - 1u;
        const uint32_t off1 = (1u << r1) - 1u;
        p.region_regs[pair] = (off0 & 0x1FFu) |
                              ((r0 & 7u) << 12) |
                              ((off1 & 0x1FFu) << 16) |
                              ((r1 & 7u) << 28);
    }
    p.region_regs[4] = 255u;

    bool is_identity = true;
    bool all_rgb_eq  = true;

    for (uint32_t ch = 0u; ch < 3u; ++ch) {
        const uint32_t sc = scales[ch];
        uint32_t y0 = (has_base && base_q16) ? base_q16[ch][0] : 0u;
        uint32_t y1 = (has_base && base_q16) ? base_q16[ch][1] : 256u;
        y0 = (uint32_t)(((uint64_t)y0 * (uint64_t)sc + 32768ull) >> 16);
        y1 = (uint32_t)(((uint64_t)y1 * (uint64_t)sc + 32768ull) >> 16);
        if (y0 > kScaleUnity) y0 = kScaleUnity;
        if (y1 > kScaleUnity) y1 = kScaleUnity;

        p.start_base[ch] = phx_gamma_q16_to_cfloat(y0, 12u);
        const uint32_t dy = (y1 > y0) ? (y1 - y0) : 0u;
        const uint32_t slope_q16 = (dy <= (UINT32_MAX >> 8)) ? (dy << 8) : UINT32_MAX;
        p.start_slope[ch] = phx_gamma_q16_to_cfloat(slope_q16, 12u);
        if (y0 > 128u) is_identity = false;

        uint32_t y_last = y0;
        for (uint32_t i = 0u; i < kHwPoints; ++i) {
            const uint32_t k = i + 1u;
            const uint32_t base_y = (has_base && base_q16) ? base_q16[ch][k] : (k * 256u);
            uint32_t y_q16 = (uint32_t)(((uint64_t)base_y * (uint64_t)sc + 32768ull) >> 16);
            if (y_q16 > kScaleUnity) y_q16 = kScaleUnity;
            y_last = y_q16;
            p.lut[ch][i] = phx_gamma_q16_to_cfloat(y_q16, 12u);

            const uint32_t expected_q16 = k * 256u;
            const uint32_t diff = (y_q16 > expected_q16) ? (y_q16 - expected_q16) : (expected_q16 - y_q16);
            if (diff > 160u) {
                is_identity = false;
            }
        }
        p.end_base[ch] = p.lut[ch][kHwPoints - 1u];
        p.end_q16[ch]  = (y_last >= 65535u) ? 65535u : (uint16_t)y_last;
    }

    for (uint32_t i = 0u; i < kHwPoints; ++i) {
        if (p.lut[0][i] != p.lut[1][i] || p.lut[0][i] != p.lut[2][i]) {
            all_rgb_eq = false;
            break;
        }
    }
    if (p.start_base[0] != p.start_base[1] || p.start_base[0] != p.start_base[2] ||
        p.start_slope[0] != p.start_slope[1] || p.start_slope[0] != p.start_slope[2]) {
        all_rgb_eq = false;
    }

    p.valid     = true;
    p.bypass    = is_identity;
    p.rgb_equal = all_rgb_eq;
    return p;
}

// Determine which OGAM RAM bank (false=RAMA, true=RAMB) to program next for tear-free double buffering,
// based on live MPCC_OGAM_CONTROL register value.
static inline bool phx_gamma_next_use_ramb(uint32_t ogam_ctrl_reg) {
    const uint32_t cur_mode = (ogam_ctrl_reg >> kOgamModeCurShift) & kOgamModeCurMask;
    const bool cur_ramb = (ogam_ctrl_reg & kOgamSelectCurBit) != 0u;
    if (cur_mode != kOgamModeRam) {
        return false; // BYPASS -> start with RAMA
    }
    return !cur_ramb; // flip RAMA <-> RAMB atomically on VBLANK
}

#ifdef __cplusplus
} // namespace phxgamma
#endif

#endif // PHX_GAMMA_POLICY_H
