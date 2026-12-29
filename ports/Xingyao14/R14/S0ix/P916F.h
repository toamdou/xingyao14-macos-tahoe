#pragma once
// Only accept the P916F SystemIO layout. Check legacy and extended fields
// before registering any CPU callbacks, including the PM timer flush.
static inline bool p916fFadt(const unsigned char *p, unsigned n) {
    if (!p || n < 232 || n > 4096) return false;
    auto word = [p](unsigned i) {
        unsigned x = 0;
        for (unsigned j=0; j<4; ++j) x |= unsigned(p[i+j]) << (8*j);
        return x;
    };
    if (word(0)!=0x50434146 || word(4)!=n || (word(112)&0x100010)!=16 ||
        p[88]!=4 || p[90]!=1 || p[91]!=4 || p[92]!=8 || word(72)!=0x800) return false;
    unsigned char sum=0;
    for (unsigned i=0; i<n; ++i) sum+=p[i];
    auto io=[&](unsigned legacy,unsigned gas,unsigned addr,unsigned bits) {
        return word(legacy)==addr && p[gas]==1 && p[gas+1]==bits && !p[gas+2] &&
               word(gas+4)==addr && word(gas+8)==0;
    };
    return !sum && io(56,148,0x400,32) && io(76,208,0x408,32) && io(80,220,0x420,64);
}
