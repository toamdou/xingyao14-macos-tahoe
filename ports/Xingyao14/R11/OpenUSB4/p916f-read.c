// One-boot P916F inventory. Apple IOPCIFamily IOPCIPrivate.h diagnostics ABI.
// No parameters, no writes, no address ranges supplied by callers.
#include <IOKit/IOKitLib.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
static io_connect_t conn;
static int acpi;
static uint32_t sample(uint64_t addr, int bar) {
    struct { uint32_t options,space,width,pad; uint64_t value,address; } p={0,bar?3u:0u,32,0,0,addr};
    struct { uint64_t value; uint32_t space,lo,hi,width,offset,options; } a={0,bar?0u:2u,(uint32_t)addr,(uint32_t)(addr>>32),32,0,0};
    _Static_assert(sizeof(p)==32 && sizeof(a)==32,"Darwin ABI");
    void *q=acpi?(void*)&a:(void*)&p;
    size_t size=32;
    kern_return_t rc=IOConnectCallStructMethod(conn,0,q,32,q,&size);
    if(rc || size!=32) {fprintf(stderr,"read failed 0x%x size=%zu\n",rc,size);exit(2);}
    return (uint32_t)(acpi?a.value:p.value);
}
static int connectTo(const char *name,unsigned type) {
    io_service_t svc=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching(name));
    if(!svc) return 0;
    kern_return_t rc=IOServiceOpen(svc,mach_task_self(),type,&conn);
    IOObjectRelease(svc);
    printf("%s open=0x%x\n",name,rc);
    return rc==0;
}
int main(void) {
    if(!connectTo("AppleACPIPCI",0x99000001)) {
        acpi=1;
        if(!connectTo("AppleACPIPlatformExpert",0)) return 1;
    }
    const uint32_t cfg[]={0x04,0x08,0x10,0x14,0x18,0x1c,0x20,0x24,0x28,0x2c,0x34,0x50,0x54,0x58,0x60,0x64,0x68,0x6c,0x70,0x74,0x78,0x80,0xa0,0xc0,0xc4,0xc8};
    const uint32_t mmio[]={0x39640,0x39864,0x38200,0x38c00,0x38c40,
        0x19800,0x19820,0x19840,0x29800,0x29820,0x29840,
        8,12,24,28,40,44,0x8008,0x800c,0x8018,0x801c,0x8028,0x802c,0x39640};
    for(unsigned i=0;i<4;i++) {
        unsigned bdf=i<2?((3+i)<<3)|1:0xc300+(3+i);
        uint64_t dev=(uint64_t)bdf<<16;
        uint32_t id=sample(dev,0);
        printf("PCI %04x id=%08x\n",bdf,id);
        if(id!=(i<2?0x14ef1022u:0x16681022u+((i-2)<<16))) continue;
        for(unsigned j=0;j<sizeof(cfg)/4;j++) printf("cfg %03x %08x\n",cfg[j],sample(dev+cfg[j],0));
        if(i<2) continue;
        unsigned base=0xb0800000u+(i-2)*0x80000u;
        for(unsigned pass=0;pass<2;pass++) {
            if(sample(dev+0x2c,0)!=0xe0051d05 || sample(dev+8,0)>>8!=0x0c0340 ||
               (sample(dev+0x50,0)&255)!=1 || (sample(dev+0x54,0)&3) ||
               (sample(dev+4,0)&2)==0 || (sample(dev+0x10,0)&~15u)!=base ||
               ((sample(dev+0x10,0)&4) && sample(dev+0x14,0))) break;
            if(sample(base+0x39640,1)!=3) break;
            for(unsigned j=0;j<sizeof(mmio)/4;j++) printf("bar%u %05x %08x\n",pass,mmio[j],sample(base+mmio[j],1));
            if(!pass) usleep(100000);
        }
    }
    IOServiceClose(conn);
    return 0;
}
