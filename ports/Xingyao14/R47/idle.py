from pathlib import Path as P
s=P(__file__).parent;d=s.parents[3]/'R47/idle';old=d.parents[1]/'R43/idle';f='PhxS0ix.cpp'
a=(old/f).read_text().replace('int xyLevel();','int xyLevel();\n    int thermal(int mode);').replace('int PhxS0ix::xyLevel()', (s/'thermal.inc').read_text().replace('static int xyRequested=-1,xyApplied=-1,xyDptc=-1;','')+'\nint PhxS0ix::xyLevel()').replace('static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *);','''static int xyRequested=-1,xyApplied=-1,xyDptc=-1;
static int xyThermal(struct sysctl_oid *,void *,int,struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy47_thmm, CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_LOCKED, nullptr, 0, xyThermal, "I", "EC0.THMM request 0 firmware 1 balanced 2 performance if allowed");
SYSCTL_INT(_debug, OID_AUTO, xy47_target, CTLFLAG_RD | CTLFLAG_LOCKED, &xyApplied, 0, "Last THMM argument, not SMU readback");
SYSCTL_INT(_debug, OID_AUTO, xy47_dptc, CTLFLAG_RD | CTLFLAG_LOCKED, &xyDptc, 0, "Firmware DPTC availability");
static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *);''').replace('&sysctl__debug_xy24_kb,','&sysctl__debug_xy24_kb, &sysctl__debug_xy47_thmm, &sysctl__debug_xy47_target, &sysctl__debug_xy47_dptc,')
(d/f).write_text(a)
p=d/'Info.plist';p.write_text((old/p.name).read_text().replace('22.10.0','22.11.0'))
# KBC0 FUJ7401 _CRS, IRQ1. Observe only status, never consume port 60.
a=a.replace('static int xyRequested=', 'static int xyKey=0;\nstatic int xyRequested=').replace('SYSCTL_PROC(_debug, OID_AUTO, xy47_thmm,','SYSCTL_INT(_debug, OID_AUTO, xy47_key, CTLFLAG_RD | CTLFLAG_LOCKED, &xyKey, 0, "KBC0 data pending on wake");\nSYSCTL_PROC(_debug, OID_AUTO, xy47_thmm,').replace('&sysctl__debug_xy47_thmm,','&sysctl__debug_xy47_key, &sysctl__debug_xy47_thmm,')
i=a.index('        __atomic_store_n(&gWake[0].flag, kWakeWaiting',a.index('xyIrq1 = ioapicRead'))
a=a[:i]+'''        // Only the observed HPT masked edge route. Retain vector, target and polarity.
        xyKey=0;
        bool kbc=gOsHint && xyIrq1==0x12041u && !(pioInb(0x64u)&0xc3u);
        if(kbc) ioapicWrite(0x12u,xyIrq1 & ~0x10000u);
'''+a[i:];j=a.index('        if (gFchGpioReg != nullptr)',i)
a=a[:j]+'''        if(kbc){
            unsigned status=pioInb(0x64u);
            ioapicWrite(0x12u,xyIrq1);
            xyKey=(status & 0xe1u)==1u;
        }
'''+a[j:];(d/f).write_text(a)
(d/f).write_text(a.replace('static int xyKey=0;','').replace('static uint32_t xyIrq1=', 'static int xyKey=0;\nstatic uint32_t xyIrq1='))
a=(d/f).read_text().replace('int xyLevel();','int xyLevel();\n    int keyLight(int off);').replace('int PhxS0ix::xyLevel()', (s/'key.inc').read_text()+'\nint PhxS0ix::xyLevel()').replace('static int xyThermal(struct sysctl_oid *,','''static int xyLamp(struct sysctl_oid *,void *,int,struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy47_lamp, CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_LOCKED, nullptr, 0, xyLamp, "I", "KBBL saved level, write 1 park or 0 restore");
static int xyThermal(struct sysctl_oid *,''').replace('&sysctl__debug_xy47_key,','&sysctl__debug_xy47_lamp, &sysctl__debug_xy47_key,')
(d/f).write_text(a)
a=a.replace('int xyLevel();','int xyLevel();\n    int fwLevel();').replace('int PhxS0ix::xyLevel()', '''int PhxS0ix::fwLevel(){
    return (inDeepIdle || sawDeepIdleSleep || gQuiesced)?-1:xyField(ecDev,"FTVL",3);
}
namespace {
static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *req){
    int v=gSelf?gSelf->fwLevel():-1;return SYSCTL_OUT(req,&v,sizeof(v));
}
}
int PhxS0ix::xyLevel()''').replace('static int xyLamp(struct sysctl_oid *,','''static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy47_ftvl, CTLTYPE_INT | CTLFLAG_RD | CTLFLAG_LOCKED, nullptr, 0, xyFw, "I", "HPT EC0 thermal mode");
static int xyLamp(struct sysctl_oid *,''').replace('&sysctl__debug_xy47_lamp,','&sysctl__debug_xy47_ftvl, &sysctl__debug_xy47_lamp,')
(d/f).write_text(a)
