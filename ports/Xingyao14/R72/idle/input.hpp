#pragma once
namespace xy62 {
inline bool button(unsigned route,unsigned high,unsigned saved,unsigned armed,unsigned streak){
    return route==0x1a047u && !high && saved==0x08151a00u && armed==0x08153a00u && streak<2;
}
inline bool key(unsigned status){return (status&0xe1u)==1u;}
inline bool event(unsigned before,unsigned after){return before!=~0u && after!=~0u && !(before&0x30000000u) && (after&0x30000000u);}
inline bool keyboard(unsigned route,unsigned high,unsigned status){
    return route==0x12041u && !high && !(status&0xc3u);
}
}
