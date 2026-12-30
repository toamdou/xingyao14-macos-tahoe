// Single verified HDMI port only. No DMUB, DDC or configuration writes.
#include <stdint.h>
#include <sys/sysctl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
static int idle(int hw, uint32_t version, uint32_t online) {
    return hw >= 0 && !(hw & 3) && version == 1 && online == 0;
}
#ifdef TEST
#include <assert.h>
int main(void) {
    assert(!idle(-1,1,0));
    for(int hw=0;hw<4096;hw++) {
        assert(idle(hw,1,0)==(hw%4==0));
        assert(!idle(hw,1,1) && !idle(hw,0,0) && !idle(hw,2,0));
    }
}
#else
int main(void) {
    // PhxFB1Config v1. Only inspect the version and online flag.
    struct { uint32_t version,online; uint8_t rest[13*4+1024]; } cfg;
    struct stat st;
    for (;;) {
        if (lstat("xy-hdmi-verified",&st) || !S_ISREG(st.st_mode) || st.st_uid) return 2;
        if (!access("off",F_OK) || errno!=ENOENT) return 2;
        if (!access("../phxboot-off",F_OK) || errno!=ENOENT) return 2;
        size_t n=sizeof cfg;
        if (sysctlbyname("debug.phxfb1_config",&cfg,&n,NULL,0) || n!=sizeof cfg) return 3;
        if (cfg.version!=1 || cfg.online) return 0;
        // hwState reads MMIO. Keep the sleep guard in the framebuffer driver.
        int hw=-1; n=sizeof hw;
        if (sysctlbyname("debug.phxfb1_hw",&hw,&n,NULL,0) || n!=sizeof hw || hw<0) return 3;
        if (!idle(hw,cfg.version,cfg.online)) return 0;
        sleep(2);
    }
}
#endif
