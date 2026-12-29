#include "P916F.h"
#include <cassert>
#include <cstdio>
int main(int argc,char **argv) {
    assert(argc==2);
    auto f=fopen(argv[1],"rb"); assert(f);
    unsigned char p[4097]; unsigned n=fread(p,1,sizeof p,f); fclose(f);
    assert(p916fFadt(p,n));
    assert(!p916fFadt(p,n-1));
    p[9]++; assert(!p916fFadt(p,n)); p[9]--;
    unsigned fields[]={0,4,56,72,76,80,88,90,91,92,112,148,152,208,212,220,224,228};
    for(auto i:fields) {
        unsigned char v=i==112 ? 16 : 1;
        p[i]+=v; p[9]-=v;
        assert(!p916fFadt(p,n));
        p[i]-=v; p[9]+=v;
    }
    puts("P916F FADT and negative cases passed");
}
