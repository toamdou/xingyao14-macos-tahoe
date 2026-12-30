// Pure C/C++ Batched GPUVM 4-Level Page-Table Walk & 64B Cache-Line Flush Policy
// (PhxBringup Build 81 — AMD Phoenix / Radeon 780M).
//
// Zero kernel headers: compiled both inside PhxBringup.kext and under host ASan+UBSan
// (test_phx_vm_walk_policy_unit.cpp).
//
// Replaces per-4K-page 4-level walks + per-PTE clflush in vmMap() and vmUnmapLocked():
//   - Walks the 4-level GPUVM tree ONCE per 2 MiB leaf table (up to 512x fewer walks/hash probes).
//   - Consumes contiguous physical runs from IOMemoryDescriptor::getPhysicalSegment(segLen).
//   - Flushes each touched 64-byte x86_64 cache line ONCE (8 PTEs per line = 8x fewer clflush).
#ifndef PHX_VM_WALK_POLICY_H
#define PHX_VM_WALK_POLICY_H

#include <stdint.h>

namespace phxvm {

static constexpr uint64_t kPageBytes     = 4096ull;
static constexpr uint32_t kLeafEntries   = 512u;
static constexpr uint32_t kLeafMask      = 511u;
static constexpr uint32_t kCacheLinePtes = 8u; // 64 bytes / sizeof(uint64_t)
static constexpr uint32_t kMinPteFrag    = 4u; // 16 pages = 64 KiB (GFX11 L1 TLB large fragment floor)
static constexpr uint32_t kMaxLeafFrag   = 8u; // 256 pages = 1 MiB (strictly < PDE0 parent_shift=9)
static constexpr uint32_t kPteFragShift  = 7u; // Linux AMDGPU_PTE_FRAG(x) = ((uint64_t)(x) & 0x1fULL) << 7

// GFX11 leaf-PT AMDGPU_PTE_FRAG bitfield helper (bits [11:7]).
static inline uint64_t pteFragBits(uint32_t frag) {
    return (static_cast<uint64_t>(frag) & 0x1full) << kPteFragShift;
}

struct LeafFragStep {
    uint32_t pages; // consecutive 4 KiB pages to stamp in this step (1..segRemPages)
    uint32_t frag;  // AMDGPU_PTE_FRAG order: 0 (4 KiB) or 4..8 (64 KiB..1 MiB)
};

// Partition a physically contiguous segment [curVa, curVa + segRemPages * 4K) inside a single
// 2 MiB leaf PT into GFX11-legal L1 TLB fragments:
//   - Every non-zero fragment satisfies:
//       (1) 4 <= frag <= 8 (64 KiB .. 1 MiB, strictly < PDE0 parent_shift=9),
//       (2) (curVa >> 12) and (curPa >> 12) are BOTH aligned to (1 << frag),
//       (3) pages == (1 << frag) <= segRemPages (never crosses leaf or segment bounds).
//   - If VA and PA differ modulo 64 KiB, they can never co-align inside this contiguous segment,
//     so the entire segment is emitted in one step with frag=0.
static inline LeafFragStep nextLeafFragStep(uint64_t curVa, uint64_t curPa,
                                            uint32_t segRemPages, bool fragEnabled) {
    if (segRemPages == 0u)
        return { 0u, 0u };
    const uint32_t minRun = 1u << kMinPteFrag; // 16 pages (64 KiB)
    if (!fragEnabled || segRemPages < minRun)
        return { segRemPages, 0u };
    // Check phase co-alignment mod 64 KiB: if misaligned relative to each other, co-alignment is impossible.
    const uint64_t minMaskBytes = (static_cast<uint64_t>(minRun) << 12) - 1ull;
    if (((curVa ^ curPa) & minMaskBytes) != 0ull)
        return { segRemPages, 0u };

    const uint64_t combPfn = (curVa | curPa) >> 12;
    const uint32_t remToMin = static_cast<uint32_t>(combPfn & (minRun - 1u));
    if (remToMin != 0u) {
        // Advance to the next 64 KiB aligned boundary with frag=0.
        const uint32_t headPages = minRun - remToMin;
        return { (headPages < segRemPages) ? headPages : segRemPages, 0u };
    }

    // Both curVa and curPa are at least 64 KiB aligned: pick largest frag in [4..8] that fits.
    for (uint32_t f = kMaxLeafFrag; f >= kMinPteFrag; --f) {
        const uint32_t run = 1u << f;
        if (run <= segRemPages && (combPfn & (run - 1u)) == 0ull)
            return { run, f };
    }
    return { segRemPages, 0u };
}

// Number of consecutive 4 KiB pages starting at `curVa` that belong to the same
// 2 MiB leaf page table, bounded by `remBytes`.
static inline uint32_t leafSpanPages(uint64_t curVa, uint64_t remBytes) {
    if (remBytes < kPageBytes)
        return 0u;
    const uint32_t startSlot = static_cast<uint32_t>((curVa >> 12) & kLeafMask);
    const uint32_t availInLeaf = kLeafEntries - startSlot;
    const uint64_t remPages = remBytes >> 12;
    return (remPages < availInLeaf) ? static_cast<uint32_t>(remPages) : availInLeaf;
}

// Number of consecutive 4 KiB pages usable from a physical segment of length `segLen`,
// bounded by `leafRemPages` remaining in the current leaf page table.
static inline uint32_t segSpanPages(uint64_t segLen, uint32_t leafRemPages) {
    if (leafRemPages == 0u || segLen < kPageBytes)
        return 0u;
    const uint64_t segPages = segLen >> 12;
    return (segPages < leafRemPages) ? static_cast<uint32_t>(segPages) : leafRemPages;
}

// Exact number of 64-byte cache lines touched by PTE slots [startSlot, startSlot + pageCount).
static inline uint32_t cacheLineFlushCount(uint32_t startSlot, uint32_t pageCount) {
    if (pageCount == 0u || startSlot >= kLeafEntries)
        return 0u;
    uint32_t endSlot = startSlot + pageCount;
    if (endSlot > kLeafEntries)
        endSlot = kLeafEntries;
    const uint32_t firstLine = startSlot & ~(kCacheLinePtes - 1u);
    const uint32_t lastLine  = (endSlot - 1u) & ~(kCacheLinePtes - 1u);
    return ((lastLine - firstLine) / kCacheLinePtes) + 1u;
}

// Flush every 64-byte cache line covering leaf[startSlot .. startSlot + pageCount - 1]
// exactly once (requires `leafBase` to be 64-byte / 4 KiB aligned).
template <typename FlushFn>
static inline uint32_t flushPteRange(uint64_t *leafBase, uint32_t startSlot,
                                     uint32_t pageCount, FlushFn flushLineFn) {
    if (!leafBase || pageCount == 0u || startSlot >= kLeafEntries)
        return 0u;
    uint32_t endSlot = startSlot + pageCount;
    if (endSlot > kLeafEntries)
        endSlot = kLeafEntries;
    uint32_t count = 0u;
    for (uint32_t line = startSlot & ~(kCacheLinePtes - 1u);
         line < endSlot;
         line += kCacheLinePtes) {
        flushLineFn(&leafBase[line]);
        count++;
    }
    return count;
}

} // namespace phxvm

#endif // PHX_VM_WALK_POLICY_H
