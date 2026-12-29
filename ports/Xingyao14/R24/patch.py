from pathlib import Path as P
s=P('../R17/S0ix/PhxS0ix.cpp').read_text()
def add(at,t):
 global s
 assert s.count(at)==1,at
 s=s.replace(at,t+'\n'+at)
add('#include <libkern/c++/OSNumber.h>','#include <libkern/c++/OSArray.h>\n#include <libkern/c++/OSData.h>')
add('static char gLastPciD0', '''static int xyPep=1, xyEnter=-1, xyExit=-1, xyKBoot=-1, xyKBefore=-1, xyKAfter=-1;
static char xyUsb[128]="unseen";''')
for key,v in [('pep','xyPep'),('entered','xyEnter'),('exited','xyExit'),('kb_boot','xyKBoot'),('kb_sleep','xyKBefore'),('kb_wake','xyKAfter')]:
 flag='RW' if key=='pep' else 'RD'
 add('SYSCTL_PROC(_debug, OID_AUTO, phxs0ix_pci_d0',f'SYSCTL_INT(_debug, OID_AUTO, xy24_{key}, CTLFLAG_{flag} | CTLFLAG_LOCKED, &{v}, 0, "P916F {key}");')
 add('    &sysctl__debug_phxs0ix_stat,',f'    &sysctl__debug_xy24_{key},')
add('SYSCTL_PROC(_debug, OID_AUTO, phxs0ix_pci_d0','SYSCTL_PROC(_debug, OID_AUTO, xy24_usb, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED, xyUsb, 0, statSysctl, "A", "XHC0/1 PMCSR before bridge suspend");')
add('    &sysctl__debug_phxs0ix_stat,','    &sysctl__debug_xy24_usb,')
add('    bool ecS0i3Entered', '    bool xyArmed{false};')
add('void PhxS0ix::probeAcpiEc()',r'''// P916F-HPT-R SSDT16, Microsoft Modern Standby revision 0.
static int xyField(IOACPIPlatformDevice *ec,const char *name,unsigned limit) {
    UInt32 value=0;
    if (!ec || ec->evaluateInteger(name,&value)!=kIOReturnSuccess || value>limit) return -1;
    return static_cast<int>(value);
}
static bool xyDsm(IOACPIPlatformDevice *ec,unsigned fn) {
    const UInt8 uuid[]={0x56,0x0d,0xe0,0x11,0x64,0xce,0xce,0x47,0x83,0x7b,0x1f,0x89,0x8f,0x9a,0xa4,0x61};
    OSObject *args[]={OSData::withBytes(uuid,16),OSNumber::withNumber(0ull,32),
                      OSNumber::withNumber(static_cast<unsigned long long>(fn),32),OSArray::withCapacity(1)};
    OSObject *out=nullptr;
    bool ok=args[0] && args[1] && args[2] && args[3] &&
        ec->evaluateObject("\\_SB.PEP._DSM",&out,args,4)==kIOReturnSuccess;
    if (!fn) {
        OSData *mask=OSDynamicCast(OSData,out);
        const UInt8 *p=mask && mask->getLength()==2 ? static_cast<const UInt8 *>(mask->getBytesNoCopy()) : nullptr;
        ok=ok && p && p[0]==0xf9 && p[1]==1;
    } else {
        OSNumber *status=OSDynamicCast(OSNumber,out);
        ok=ok && status && status->unsigned64BitValue()==0;
    }
    OSSafeReleaseNULL(out);
    for (auto &arg:args) { OSSafeReleaseNULL(arg); }
    return ok;
}''')
add('            gSt.ecReady = 1;', '            xyKBoot=xyField(dev,"KBBL",2);')
add('            if (ecDev && gLps0 != 0', '''            xyKBefore=xyField(ecDev,"KBBL",2);
            xyEnter=xyExit=-1;
            if (!xyArmed && xyPep==1 && !gLps0 && !gEcMods && xyKBefore>=0 &&
                xyField(ecDev,"MSFL",1)==0 && xyDsm(ecDev,0)) {
                xyArmed=true;
                bool ok=xyDsm(ecDev,7);
                xyEnter=ok && xyField(ecDev,"MSFL",1)==1;
                if (!xyEnter) xyPep=0;
            }''')
add('        if (ecDev && ecS0i3Entered)', '''        if (ecDev && xyArmed) {
            bool ok=xyDsm(ecDev,8);
            xyExit=ok && xyField(ecDev,"MSFL",1)==0;
            xyArmed=false;
            if (!xyExit) xyPep=0;
        }
        if (wasDeepIdle) xyKAfter=xyField(ecDev,"KBBL",2);''')
add("    gLastPciD0[0] =",'    unsigned xyPm[2]={0x10000,0x10000};')
add('            if ((pm & 3u) == 0 || sl.d3Set)', '''            if (sl.vid==0x1022 && (sl.did==0x15b9 || sl.did==0x15ba)) xyPm[sl.did-0x15b9]=pm;''')
add('        snprintf(gLastPciD0, sizeof(gLastPciD0), "all-D3");','')
s=s.replace('"all-D3");','"all-D3");\n    snprintf(xyUsb,sizeof(xyUsb),"15b9=%x 15ba=%x (10000=unknown)",xyPm[0],xyPm[1]);')
P('S0ix/PhxS0ix.cpp').write_text(s)
add('    void formatPcieAspm(char *out, size_t cap);','    int xyLevel();')
add('SYSCTL_PROC(_debug, OID_AUTO, xy24_usb', '''static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy24_kb, CTLTYPE_INT | CTLFLAG_RD | CTLFLAG_LOCKED, nullptr, 0, xyRead, "I", "P916F firmware keyboard level 0/1/2, -1 unknown");''')
add('    &sysctl__debug_xy24_usb,','    &sysctl__debug_xy24_kb,')
add('void PhxS0ix::probeAcpiEc()', '''int PhxS0ix::xyLevel() {
    if (inDeepIdle || sawDeepIdleSleep || gQuiesced) return -1;
    return xyField(ecDev,"KBBL",2);
}
static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *req) {
    int value=gSelf ? gSelf->xyLevel() : -1;
    return SYSCTL_OUT(req,&value,sizeof(value));
}''')
s=s.replace('xyKBefore>=0 &&','xyKBefore>=0 && ecDev->validateObject("_Q11")==kIOReturnSuccess &&')
P('S0ix/PhxS0ix.cpp').write_text(s)
s=s.replace('static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *req) {','namespace {\nstatic int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *req) {').replace('return SYSCTL_OUT(req,&value,sizeof(value));','return SYSCTL_OUT(req,&value,sizeof(value));\n}')
P('S0ix/PhxS0ix.cpp').write_text(s)
