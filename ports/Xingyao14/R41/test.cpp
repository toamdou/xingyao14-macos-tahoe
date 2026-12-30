#include <initializer_list>
#include "input.h"
#include <cassert>
#include <cstdio>
int main(){
    using namespace xy41;
    for(unsigned i=0;i<65536;i++){
        unsigned v=((i&255)<<8)|((i>>8)<<24)|0x150000u;
        assert(!(restore(v)&(status|wake)));
        assert(!(enable(v)&status));
        assert(restore(enable(v))==(v&~(status|wake)));
        if(eligible(v))assert(!(v&status) && (v&0x3f00)==0x1b00 && (enable(v)^v)==wake);
    }
    for(unsigned v:{0x08151a00u,0xffffffffu,0u,0x08141b00u,0x18151b00u,0x28151b00u,0x08153b00u,0x08150b00u,0x08151300u})assert(!eligible(v));
    assert(eligible(0x08151b00u));
    assert(streak(1,1999,true)==2 && !streak(1,2000,true) && !streak(1,1,false));
    puts("65536 GPIO combinations, line state and rapid wake cases passed");
}
