#pragma once
#include <stdint.h>
// Offline H255 build model only. Never install. Verify selector 30 before release.
#define PHX_TOPOLOGY_VERSION       1u
#define PHX_TOPOLOGY_CAPTURED      1u
#define PHX_TOPOLOGY_RUNTIME_READY 2u

struct phx_topology {
    uint32_t version;
    uint32_t flags;
    uint32_t vendor;
    uint32_t device;
    uint32_t revision;
    uint32_t subvendor;
    uint32_t subdevice;
    uint32_t num_shader_engines;
    uint32_t num_shader_arrays_per_engine;
    uint32_t num_cu_per_sh;
    uint32_t num_rb_pipes;
    uint32_t enabled_rb_pipes_mask;
    uint32_t cu_active_number;
    uint32_t cu_bitmap[4][4];
    uint32_t reserved[3];
};

static inline int phx_topology_valid(const struct phx_topology *p) {
    if (!p || p->version != PHX_TOPOLOGY_VERSION || !(p->flags & PHX_TOPOLOGY_CAPTURED) ||
        (p->flags & ~(PHX_TOPOLOGY_CAPTURED | PHX_TOPOLOGY_RUNTIME_READY)) ||
        p->vendor != 0x1002u || p->device > 0xffffu || p->revision > 0xffu ||
        p->subvendor > 0xffffu || p->subdevice > 0xffffu ||
        !p->num_shader_engines || p->num_shader_engines > 4u ||
        !p->num_shader_arrays_per_engine || p->num_shader_arrays_per_engine > 4u ||
        !p->num_cu_per_sh || p->num_cu_per_sh > 32u ||
        !p->num_rb_pipes || p->num_rb_pipes > 32u || !p->enabled_rb_pipes_mask ||
        p->reserved[0] || p->reserved[1] || p->reserved[2]) {
        return 0;
    }
    uint32_t cu_mask = 0xffffffffu >> (32u - p->num_cu_per_sh);
    uint32_t rb_mask = 0xffffffffu >> (32u - p->num_rb_pipes);
    if (p->enabled_rb_pipes_mask & ~rb_mask) {
        return 0;
    }
    uint32_t count = 0;
    for (unsigned se = 0; se < 4u; ++se) {
        for (unsigned sa = 0; sa < 4u; ++sa) {
            uint32_t m = p->cu_bitmap[se][sa];
            if (m & ~cu_mask) {
                return 0;
            }
            if ((se >= p->num_shader_engines || sa >= p->num_shader_arrays_per_engine) && m) {
                return 0;
            }
            while (m) {
                m &= m - 1u;
                ++count;
            }
        }
    }
    return count != 0u && count == p->cu_active_number;
}


static_assert(sizeof(phx_topology)==128,"selector 30");
static inline const phx_topology *phx_find_topology(uint16_t v,uint16_t d,uint8_t r,uint16_t sv,uint16_t sd) {
    static const phx_topology t={1,3,0x1002,0x1900,0xba,0x1d05,0xe005,1,2,6,4,15,12,{{63,63}}, {0}};
    return v==t.vendor && d==t.device && r==t.revision && sv==t.subvendor && sd==t.subdevice && phx_topology_valid(&t) ? &t : nullptr;
}
