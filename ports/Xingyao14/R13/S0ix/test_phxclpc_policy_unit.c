// Host ASan+UBSan unit test for PhxCLPC per-core QoS/Urgency CPPC policy (PhxS0ix v22.0).
#include "phx_clpc_policy.h"

#include <assert.h>
#include <stdio.h>

static void check_msr_invariants(const PhxClpcCaps *caps, const PhxClpcDecision *d) {
    assert(d->should_write);
    assert((d->req_msr >> 32) == 0ull);          // reserved high 32 bits must be 0
    assert(((d->req_msr >> 16) & 0xFFu) == 0u);  // desired_perf = 0 (autonomous active mode)
    const uint8_t max_p = (uint8_t)(d->req_msr & 0xFFu);
    const uint8_t min_p = (uint8_t)((d->req_msr >> 8) & 0xFFu);
    const uint8_t epp   = (uint8_t)((d->req_msr >> 24) & 0xFFu);
    assert(max_p == d->max_perf);
    assert(min_p == d->min_perf);
    assert(epp   == d->epp);
    assert(max_p <= caps->highest);
    assert(max_p >= caps->lowest);
    assert(min_p >= caps->lowest);
    assert(min_p <= max_p);
}

static void test_ryzen_7840hs_all_cores(void) {
    // Exact live Ryzen 7 7840HS CAP1 per-core highest values from debug.phx_cppc_dump
    static const uint8_t kHighest[8] = { 202, 232, 220, 232, 208, 196, 226, 214 };
    const PhxClpcProfile prof = phx_clpc_default_profile();

    for (int core = 0; core < 8; core++) {
        const uint64_t raw_cap1 = 16ull | (42ull << 8) | (145ull << 16) | ((uint64_t)kHighest[core] << 24);
        const PhxClpcCaps caps = phx_clpc_parse_cap1(raw_cap1);
        assert(phx_clpc_caps_valid(&caps));
        assert(caps.lowest == 16 && caps.lnl == 42 && caps.nominal == 145 && caps.highest == kHighest[core]);

        // Idle default: AC skips WRMSR (-1), Battery writes idle_epp_dc=248 (Apple-XCPM)
        PhxClpcDecision d_idle_ac = phx_clpc_decide(&caps, &prof, true, PHX_URG_NONE, 0, 0);
        assert(!d_idle_ac.should_write);
        assert(d_idle_ac.tier == PHX_CLPC_TIER_IDLE);
        PhxClpcDecision d_idle_dc = phx_clpc_decide(&caps, &prof, false, PHX_URG_NONE, 0, 0);
        check_msr_invariants(&caps, &d_idle_dc);
        assert(d_idle_dc.tier == PHX_CLPC_TIER_IDLE && d_idle_dc.epp == 248);

        // REAL_TIME on AC vs Battery: preserves each core's own preferred-core highest!
        PhxClpcDecision d_rt_ac = phx_clpc_decide(&caps, &prof, true, PHX_URG_REAL_TIME, 8333333, 123456);
        check_msr_invariants(&caps, &d_rt_ac);
        assert(d_rt_ac.tier == PHX_CLPC_TIER_RT);
        assert(d_rt_ac.max_perf == kHighest[core]);
        assert(d_rt_ac.min_perf == 42);
        assert(d_rt_ac.epp == 0);

        PhxClpcDecision d_rt_dc = phx_clpc_decide(&caps, &prof, false, PHX_URG_REAL_TIME, 8333333, 123456);
        check_msr_invariants(&caps, &d_rt_dc);
        assert(d_rt_dc.max_perf == kHighest[core]);
        assert(d_rt_dc.min_perf == 42);
        assert(d_rt_dc.epp == 32);

        // Default profile uses Apple-XCPM mode (use_task_qos=2): TIER_0 + TIER_0 -> FG
        PhxClpcDecision fg_ac = phx_clpc_decide(&caps, &prof, true, PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_0);
        check_msr_invariants(&caps, &fg_ac);
        assert(fg_ac.tier == PHX_CLPC_TIER_FG && fg_ac.epp == 32 && fg_ac.max_perf == kHighest[core]);

        PhxClpcDecision fg_dc = phx_clpc_decide(&caps, &prof, false, PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_0);
        check_msr_invariants(&caps, &fg_dc);
        assert(fg_dc.tier == PHX_CLPC_TIER_FG && fg_dc.epp == 64 && fg_dc.max_perf == kHighest[core]);

        // Default / TIER_1 -> NORM (epp_norm_dc=168)
        PhxClpcDecision nm_dc = phx_clpc_decide(&caps, &prof, false, PHX_URG_NORMAL, PHX_QOS_TIER_1, 0);
        check_msr_invariants(&caps, &nm_dc);
        assert(nm_dc.tier == PHX_CLPC_TIER_NORM && nm_dc.epp == 168 && nm_dc.max_perf == kHighest[core] && nm_dc.min_perf == 16);

        // Utility TIER_2 (3) & TIER_3 (4) (epp_util_dc=216)
        for (uint64_t uq = PHX_QOS_TIER_2; uq <= PHX_QOS_TIER_3; uq++) {
            PhxClpcDecision ut_dc = phx_clpc_decide(&caps, &prof, false, PHX_URG_NORMAL, uq, 0);
            check_msr_invariants(&caps, &ut_dc);
            assert(ut_dc.tier == PHX_CLPC_TIER_UTIL && ut_dc.epp == 216 && ut_dc.max_perf == kHighest[core]);
        }

        // Background (urgency 1, urgency 4, or NORMAL with TIER_4=5 / TIER_5=6): capped to nominal=145 on Battery!
        const int bg_urg[4] = { PHX_URG_BACKGROUND, PHX_URG_LOWPRI, PHX_URG_NORMAL, PHX_URG_NORMAL };
        const uint64_t bg_arg[4] = { 0, 0, PHX_QOS_TIER_4, PHX_QOS_TIER_5 };
        for (int k = 0; k < 4; k++) {
            PhxClpcDecision bg_dc = phx_clpc_decide(&caps, &prof, false, bg_urg[k], bg_arg[k], 0);
            check_msr_invariants(&caps, &bg_dc);
            assert(bg_dc.tier == PHX_CLPC_TIER_BG);
            assert(bg_dc.epp == 248);
            assert(bg_dc.max_perf == 145); // nominal efficiency ceiling on Battery!
            assert(bg_dc.min_perf == 16);

            PhxClpcDecision bg_ac = phx_clpc_decide(&caps, &prof, true, bg_urg[k], bg_arg[k], 0);
            check_msr_invariants(&caps, &bg_ac);
            assert(bg_ac.tier == PHX_CLPC_TIER_BG);
            assert(bg_ac.epp == 224);
            assert(bg_ac.max_perf == kHighest[core]); // bg_cap_mode=1 uncapped on AC
        }
    }
}

static void test_qos_modes_and_caps_edge_cases(void) {
    const PhxClpcCaps caps = phx_clpc_parse_cap1(16ull | (42ull << 8) | (145ull << 16) | (232ull << 24));
    PhxClpcProfile p = phx_clpc_default_profile();

    // use_task_qos == 1: TIER_0 (1) boosts FG, TIER_2/3 clamps UTIL, TIER_4/5 clamps BG
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_1, PHX_QOS_TIER_0, 1) == PHX_CLPC_TIER_FG);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_5, 1) == PHX_CLPC_TIER_BG);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_5, PHX_QOS_TIER_0, 1) == PHX_CLPC_TIER_BG);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_1, PHX_QOS_TIER_2, 1) == PHX_CLPC_TIER_UTIL);

    // use_task_qos == 2: exact Tahoe XCPM max(rank[tq], rank[pq]) clamp
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_0, 2) == PHX_CLPC_TIER_FG);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_UNSPECIFIED, 2) == PHX_CLPC_TIER_NORM);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_5, 2) == PHX_CLPC_TIER_BG);

    // use_task_qos == 0: thread tier only
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_1, PHX_QOS_TIER_0, 0) == PHX_CLPC_TIER_NORM);
    assert(phx_clpc_classify(PHX_URG_NORMAL, PHX_QOS_TIER_0, PHX_QOS_TIER_5, 0) == PHX_CLPC_TIER_FG);

    // bg_cap_mode == 2 caps AC BG too; bg_cap_mode == 3 caps Battery UTIL too
    p.bg_cap_mode = 2;
    assert(phx_clpc_decide(&caps, &p, true, PHX_URG_BACKGROUND, 0, 0).max_perf == 145);
    p.bg_cap_mode = 3;
    assert(phx_clpc_decide(&caps, &p, false, PHX_URG_NORMAL, PHX_QOS_TIER_2, 0).max_perf == 145);
    p.bg_cap_mode = 0;
    assert(phx_clpc_decide(&caps, &p, false, PHX_URG_BACKGROUND, 0, 0).max_perf == 232);

    // Optional idle_epp >= 0 writes idle EPP
    p.idle_epp_dc = 255;
    PhxClpcDecision d_ie = phx_clpc_decide(&caps, &p, false, PHX_URG_NONE, 0, 0);
    check_msr_invariants(&caps, &d_ie);
    assert(d_ie.epp == 255 && d_ie.min_perf == 16 && d_ie.max_perf == 232);

    // Out-of-range EPP clamped cleanly
    p.epp_rt_ac = -99;
    assert(phx_clpc_decide(&caps, &p, true, PHX_URG_REAL_TIME, 0, 0).epp == 0);
    p.epp_bg_dc = 999;
    assert(phx_clpc_decide(&caps, &p, false, PHX_URG_BACKGROUND, 0, 0).epp == 255);

    // Unknown urgency safely falls back to NORM
    assert(phx_clpc_classify(-1, 0, 0, 1) == PHX_CLPC_TIER_NORM);
    assert(phx_clpc_classify(99, 0, 0, 1) == PHX_CLPC_TIER_NORM);

    // Corrupt / uninitialized CAP1 MUST never authorize a WRMSR
    PhxClpcCaps bad0 = { 0, 0, 0, 0 };
    PhxClpcCaps bad1 = { 50, 40, 100, 30 };
    PhxClpcCaps bad2 = { 16, 250, 145, 200 };
    assert(!phx_clpc_caps_valid(&bad0));
    assert(!phx_clpc_caps_valid(&bad1));
    assert(!phx_clpc_caps_valid(&bad2));
    assert(!phx_clpc_decide(&bad0, &p, true, PHX_URG_REAL_TIME, 0, 0).should_write);
    assert(!phx_clpc_decide(&bad1, &p, true, PHX_URG_REAL_TIME, 0, 0).should_write);
    assert(!phx_clpc_decide(NULL, &p, true, PHX_URG_REAL_TIME, 0, 0).should_write);
    assert(!phx_clpc_decide(&caps, NULL, true, PHX_URG_REAL_TIME, 0, 0).should_write);
}

static void test_rt_idle_cstate_guard(void) {
    bool c1 = false;
    // Mode 0: off
    assert(!phx_clpc_idle_rt_guard(0, PHX_CLPC_TIER_RT, 500, 1, &c1) && !c1);
    // Mode 1: per-CPU RT < 2000 us -> cap C3 to C2 (force_c1=false)
    assert(phx_clpc_idle_rt_guard(1, PHX_CLPC_TIER_RT, 500, 0, &c1) && !c1);
    assert(!phx_clpc_idle_rt_guard(1, PHX_CLPC_TIER_RT, 2000, 1, &c1) && !c1); // long idle -> allow CC6!
    assert(!phx_clpc_idle_rt_guard(1, PHX_CLPC_TIER_BG, 500, 1, &c1) && !c1);
    // Mode 2: per-CPU RT < 2000 us -> force C1 HLT
    assert(phx_clpc_idle_rt_guard(2, PHX_CLPC_TIER_RT, 1999, 0, &c1) && c1);
    assert(!phx_clpc_idle_rt_guard(2, PHX_CLPC_TIER_RT, 2500, 1, &c1) && !c1);
    // Mode 3: global RT active -> cap C3 to C2
    assert(phx_clpc_idle_rt_guard(3, PHX_CLPC_TIER_BG, 5000, 1, &c1) && !c1);
    assert(!phx_clpc_idle_rt_guard(3, PHX_CLPC_TIER_RT, 500, 0, &c1) && !c1);
}

static void test_exhaustive_matrix(void) {
    const PhxClpcCaps caps = phx_clpc_parse_cap1(16ull | (42ull << 8) | (145ull << 16) | (220ull << 24));
    const PhxClpcProfile prof = phx_clpc_default_profile();
    for (int ac = 0; ac <= 1; ac++) {
        for (int u = 0; u <= 4; u++) {
            for (uint64_t a1 = 0; a1 < 8; a1++) {
                for (uint64_t a2 = 0; a2 < 8; a2++) {
                    PhxClpcDecision d = phx_clpc_decide(&caps, &prof, ac != 0, u, a1, a2);
                    assert(d.tier >= PHX_CLPC_TIER_IDLE && d.tier < PHX_CLPC_TIER_COUNT);
                    if (u == PHX_URG_NONE && ac != 0) {
                        assert(!d.should_write);
                    } else {
                        check_msr_invariants(&caps, &d);
                    }
                }
            }
        }
    }
}

static void test_preferred_core_choose_cpu(void) {
    // Exact 16 logical CPUs on MECHREVO WUJIE 14 (Ryzen 7 7840HS):
    // Core0(0,1)=202, Core1(2,3)=232, Core2(4,5)=220, Core3(6,7)=232,
    // Core4(8,9)=208, Core5(10,11)=196, Core6(12,13)=226, Core7(14,15)=214
    static const uint8_t kHi[16] = { 202,202, 232,232, 220,220, 232,232, 208,208, 196,196, 226,226, 214,214 };
    PhxClpcCpuView v[16];
    for (int i = 0; i < 16; i++) { v[i].highest = kHi[i]; v[i].online = 1; v[i].idle = 1; v[i].pad = 0; }

    // 1. All idle, no preferred -> must pick Core 1 primary SMT0 (cpu 2, highest=232)
    PhxClpcChooseResult r = phx_clpc_choose_cpu(0, 15, -1, 12, v, 16);
    assert(r.cpu == 2 && r.reason == PHX_CHOOSE_GOLDEN_IDLE);

    // 2. Low preferred Core 5 (cpu 10, highest=196, gap 36 > margin 12) -> promoted to golden cpu 2 (232)!
    r = phx_clpc_choose_cpu(0, 15, 10, 12, v, 16);
    assert(r.cpu == 2 && r.reason == PHX_CHOOSE_GOLDEN_IDLE);

    // 3. Warm near-top preferred Core 2 (cpu 4, highest=220, gap 12 <= margin 12) -> keeps cache-warm cpu 4!
    r = phx_clpc_choose_cpu(0, 15, 4, 12, v, 16);
    assert(r.cpu == 4 && r.reason == PHX_CHOOSE_WARM_PREFERRED);

    // 4. Core 1 SMT0 busy (cpu 2 busy): MUST avoid SMT sibling cpu 3 and pick next clean golden Core 3 (cpu 6, 232)!
    v[2].idle = 0;
    r = phx_clpc_choose_cpu(0, 15, 3, 12, v, 16);
    assert(r.cpu == 6 && r.reason == PHX_CHOOSE_GOLDEN_IDLE);

    // 5. Core 1 & Core 3 SMT0 busy -> picks Core 6 (cpu 12, 226), never Core 0 (202) or Core 5 (196)!
    v[6].idle = 0;
    r = phx_clpc_choose_cpu(0, 15, -1, 12, v, 16);
    assert(r.cpu == 12 && r.reason == PHX_CHOOSE_GOLDEN_IDLE);

    // 6. All 8 physical cores have SMT0 busy (8 active threads) -> 9th thread spills onto golden SMT1 cpu 3 (232)!
    for (int c = 0; c < 16; c += 2) v[c].idle = 0;
    r = phx_clpc_choose_cpu(0, 15, 11, 12, v, 16);
    assert(r.cpu == 3 && r.reason == PHX_CHOOSE_SMT_SPILL);

    // 7. All 16 CPUs busy -> returns -1 fallback
    for (int c = 0; c < 16; c++) v[c].idle = 0;
    r = phx_clpc_choose_cpu(0, 15, 2, 12, v, 16);
    assert(r.cpu == -1 && r.reason == PHX_CHOOSE_FALLBACK);

    // 8. Offline/halted golden core skipped cleanly
    v[2].idle = 1; v[2].online = 0;
    v[14].idle = 1; v[14].online = 1; v[15].idle = 1; v[15].online = 1;
    r = phx_clpc_choose_cpu(0, 15, -1, 12, v, 16);
    assert(r.cpu == 14 && r.reason == PHX_CHOOSE_GOLDEN_IDLE);
}

int main(void) {
    test_ryzen_7840hs_all_cores();
    test_qos_modes_and_caps_edge_cases();
    test_rt_idle_cstate_guard();
    test_exhaustive_matrix();
    test_preferred_core_choose_cpu();
    printf("PASS: test_phxclpc_policy_unit (all 8 Ryzen 7 7840HS preferred cores, QoS modes, RT C-state guard, pmChooseCPU SMT steering, exhaustive matrix)\n");
    return 0;
}
