from pathlib import Path as P
import os,sys,shutil,subprocess as sp
src=P(__file__).resolve().parent;out=P(sys.argv[1]).resolve();base=out.parent/'R28/src/idle';d=out/'idle';d.mkdir(exist_ok=True)
for f in ['build.sh','kmod_info.c','P916F.h','Info.plist','phx_clpc_policy.h','test_h255.cpp','test_board.cpp']:shutil.copy2(base/f,d)
for f in ['ax210.h','ax210.inc']:shutil.copy2(src/f,d)
s=(base/'PhxS0ix.cpp').read_text()
def edit(a,b):
 global s
 if s.count(a)!=1:raise ValueError(a)
 s=s.replace(a,b)
edit('    int xyLevel();','    int xyLevel();\n    int xyAx(int set);')
edit('static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *);','''static int xyAxSysctl(struct sysctl_oid *,void *,int,struct sysctl_req *);
SYSCTL_PROC(_debug, OID_AUTO, xy32_ax210, CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_LOCKED, nullptr, 0, xyAxSysctl, "I", "P916F AX210 link ASPM only");
static int xyStep=-1;
SYSCTL_INT(_debug, OID_AUTO, xy32_pep_stage, CTLFLAG_RD | CTLFLAG_LOCKED, &xyStep, 0, "P916F PEP stage");
static int xyRead(struct sysctl_oid *, void *, int, struct sysctl_req *);''')
edit('&sysctl__debug_xy24_pep,','&sysctl__debug_xy32_ax210, &sysctl__debug_xy32_pep_stage, &sysctl__debug_xy24_pep,')
edit('int PhxS0ix::xyLevel() {','#include "ax210.inc"\nint PhxS0ix::xyLevel() {')
a=s.index('            if (!xyArmed && xyPep');b=s.index('                xyArmed=true;',a)
s=s[:a]+'''            // KBBL and the key event _Q11 do not participate in Modern Standby.
            // EC identity and GPE are already verified in probeAcpiEc().
            xyStep=0;
            if (ecDev && gOsHint==1 && !xyArmed && xyPep==1 && !gLps0 && !gEcMods &&
                (xyStep=1,xyField(ecDev,"MSFL",1)==0) && (xyStep=2,xyDsm(ecDev,0))) {
                xyStep=3;
'''+s[b:]
edit('if (!xyEnter) xyPep=0;', 'if (!xyEnter) xyPep=0; else xyStep=4;')
edit('if (!xyExit) xyPep=0;', 'if (!xyExit) xyPep=0; else if(xyEnter) xyStep=5;')
edit('    if (doAspmOn)\n        aspmSleep();','')
edit('    const bool doAspmOn = (mask & 0x400u) != 0;','')
edit('    if (gSelf && val != 0)','    if (val & 0xc00) return EINVAL; // use xy32_ax210\n    if (gSelf && val != 0)')
edit('if (!sl.l1ssCap || !sl.pcieCap || sl.isBridge != (wantBridge != 0))','if (sl.d3Bit!=0x40 || !sl.l1ssCap || !sl.pcieCap || sl.isBridge != (wantBridge != 0))')
edit('vid == 0x8086u && did == 0x2725u && dev == 0 && fn == 0','vid == 0x8086u && did == 0x2725u && bus == 1 && dev == 0 && fn == 0')
info=d/'Info.plist';info.write_text(info.read_text().replace('22.7.0','22.8.0'))
(d/'PhxS0ix.cpp').write_text(s)
os.environ['TMPDIR']=str(out/'tmp');sp.run(['bash',d/'build.sh',out.parent/'MacKernelSDK'],check=True)
k=d/'build/PhxS0ix.kext'
for args in [['codesign','-fs','-',k],['codesign','--verify','--strict',k],['dwarfdump','--uuid',k/'Contents/MacOS/PhxS0ix']]:sp.run(args,check=True)
