from pathlib import Path as P
import os,subprocess as sp,shutil
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R54';b=r/'R51';os.environ['TMPDIR']=str(d/'tmp')
shutil.copytree(b/'idle',d/'idle',dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
p=d/'idle/PhxS0ix.cpp';a=p.read_text().replace('    int xyLevel();','    int xyLevel();\n    int board54(int field);')
fields=['TEMP','FNS0','FNS1','KBFN','WINS','CPLS','TPST','LIDS','ACIN','MSFL'];limits=[125,65534,65534]+[1]*7
reg='static int xy54Read(struct sysctl_oid *,void *,int,struct sysctl_req *);\n';ids=''
for i,k in enumerate(fields):
 n='xy54_'+k.lower();reg+=f'SYSCTL_PROC(_debug, OID_AUTO, {n}, CTLTYPE_INT | CTLFLAG_RD | CTLFLAG_LOCKED, nullptr, {i}, xy54Read, "I", "HPT EC {k} raw");\n';ids+=f'    &sysctl__debug_{n},\n'
a=a.replace('static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *);',reg+'static int xyFw(struct sysctl_oid *,void *,int,struct sysctl_req *);').replace('    &sysctl__debug_xy24_kb_boot,',ids+'    &sysctl__debug_xy24_kb_boot,')
a=a.replace('int PhxS0ix::fwLevel(){','''int PhxS0ix::board54(int field){
    static const char* const names[]={NAMES};
    static const unsigned limits[]={LIMITS};
    if((unsigned)field>=sizeof(limits)/sizeof(*limits)||!gSt.ecReady||!ecDev||inDeepIdle||sawDeepIdleSleep||gQuiesced)return -1;
    return xyField(ecDev,names[field],limits[field]);
}
namespace {
static int xy54Read(struct sysctl_oid *,void *,int index,struct sysctl_req *req){
    int value=gSelf?gSelf->board54(index):-1;
    return SYSCTL_OUT(req,&value,sizeof(value));
}
}
int PhxS0ix::fwLevel(){'''.replace('NAMES',','.join('"'+k+'"' for k in fields)).replace('LIMITS',','.join(map(str,limits))))
assert a.count('&sysctl__debug_xy54_')==10;exec((s/'lamp.py').read_text());p.write_text(a);p=p.parent/'Info.plist';p.write_text(p.read_text().replace('22.12.0','22.13.0'))
k=d/'idle/build/PhxS0ix.kext';sp.run(['sh',d/'idle/build.sh',r/'MacKernelSDK'],check=True);sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
uid=sp.check_output(['dwarfdump','--uuid',k/'Contents/MacOS/PhxS0ix'],text=True).split()[1];print(uid)
p=d/'r18-power.sh';a=(b/p.name).read_text();assert a.count('49D47699-68CB-34A2-AA19-CBD43D1BEC12')==1;p.write_text(a.replace('49D47699-68CB-34A2-AA19-CBD43D1BEC12',uid));p.chmod(0o755)
