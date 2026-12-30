#pragma once
namespace xy41 {
constexpr unsigned status=0x30000000u, wake=1u<<13;
// HPT BLTP7853: keep the controller's active-low level, debounce and pulls.
// Do not unmask a disabled source or arm a held/pending/data-low line.
inline bool eligible(unsigned v) {
    return (v & (status|0x02810000u|0x3f00u))==0x11b00u;
}
inline unsigned enable(unsigned v) {return (v & ~status)|wake;}
inline unsigned restore(unsigned v) {return v & ~(status|wake);}
inline unsigned streak(unsigned count,unsigned ms,bool touchOnly) {
    return touchOnly && ms < 2000 ? (count<2 ? count+1 : 2) : 0;
}
}
