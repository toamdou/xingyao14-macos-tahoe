from pathlib import Path as P
import os,shutil,subprocess as sp,hashlib
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R56';t=d/'tmp';t.mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(t)
for src in ('R48/bringup','R48/amd','R54/idle'):shutil.copytree(r/src,d/P(src).name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
p=d/'idle/PhxS0ix.cpp';assert hashlib.sha256(p.read_bytes()).hexdigest()=='55909e89941f8162cb962c6a10e54c98228df0d1f493ab935359380f157baca4'
a=p.read_text().replace('        gOsHint = 1;', '        gOsHint = 0; // retain power domains until board residency is proven').replace('xyPad==1 && gOsHint==1 && xyRapid<2','xyPad==1 && xyRapid<2').replace('bool kbc=gOsHint && xyIrq1','bool kbc=(gOsHint || (gSt.ecReady && gGpioWake==1 && gSt.cStateBase==0x413)) && xyIrq1')
i=a.index('int PhxS0ix::thermal(int mode){');j=a.index('namespace {',i);a=a[:i]+'int PhxS0ix::thermal(int){return ENOTSUP;}\n'+a[j:];p.write_text(a)
p=d/'idle/Info.plist';p.write_text(p.read_text().replace('22.13.0','22.15.0'))
p=d/'bringup/PhxBringup.cpp';assert hashlib.sha256(p.read_bytes()).hexdigest()=='0a79bee932ac0c684028c2627c36cca84d4b5cf4bb9f73f91d4fb88df123a6ed'
a=p.read_text();fields=['TotalMs','PciMs','TestMs','DcnMs','GcMs','SmuTimeouts','TestResp','TestArg','IfResp','IfVersion']
for f in fields:
 name='phx56_'+f.lower();a=a.replace('    int wakeFlags;',f'    int xy{f};\n    int wakeFlags;').replace('PHX_PM_RO(phx_wake_flags',f'PHX_PM_RO({name}, xy{f}, "HPT wake {f}");\nPHX_PM_RO(phx_wake_flags').replace('    &sysctl__debug_phx_wake_stage,',f'    &sysctl__debug_{name},\n    &sysctl__debug_phx_wake_stage,')
a=a.replace('    bool smuUsed{false};','''    bool smuUsed{false};
    uint64_t xyWakeStart{0};
    int xyElapsed() const {
        uint64_t start=__atomic_load_n(&xyWakeStart,__ATOMIC_ACQUIRE),ns=0;
        if(!start)return -1;
        absolutetime_to_nanoseconds(mach_absolute_time()-start,&ns);
        return static_cast<int>(ns/1000000ull);
    }''').replace('        phxWakeTrace(0xB1u);','''        if(suspended && deepIdleSleep && pciDeviceId==0x1900){
            gPm.xySmuTimeouts=0;gPm.xyTestResp=gPm.xyTestArg=-1;
            gPm.xyIfResp=gPm.xyIfVersion=-1;
            __atomic_store_n(&xyWakeStart,mach_absolute_time(),__ATOMIC_RELEASE);
        }
        phxWakeTrace(0xB1u);''')
for code,f in [('B2','PciMs'),('B5','TestMs'),('BA','DcnMs'),('B3','GcMs'),('B4','TotalMs')]:
 k='phxWakeTrace(0x'+code+'u);';a=a.replace(k, k+' if(xyElapsed()>=0)gPm.xy'+f+'=xyElapsed();')
a=a.replace('        pmPaused = false;\n        phxWakeTrace(0xB4u); if(xyElapsed()>=0)gPm.xyTotalMs=xyElapsed();','''        phxWakeTrace(0xB4u); if(xyElapsed()>=0)gPm.xyTotalMs=xyElapsed();
        __atomic_store_n(&xyWakeStart,0ull,__ATOMIC_RELEASE);
        pmPaused = false;''')
assert 'xyWakeStart,0ull' in a
a=a.replace('                if (tresp ==','                if(xyElapsed()>=0){gPm.xyTestResp=tresp;gPm.xyTestArg=tout;}\n                if (tresp ==')
# One wall-clock budget for unanswered primary mailbox polls. Keep normal boot and runtime limits.
i=a.index('uint32_t PhxBringup::smuPoll() const');j=a.index('IOReturn PhxBringup::smuMessage',i)
a=a[:i]+a[i:j].replace('        IODelay(10);','''        if((i&31u)==0 && xyElapsed()>=250){++gPm.xySmuTimeouts;return 0;}
        IODelay(10);''')+a[j:]
a=a.replace('    if (smuMessage(PHX_PPSMC_GetDriverIfVersion, 0, &ifv, &after) != kIOReturnSuccess || ifv != PHX_PPSMC_Result_OK ||','''    const auto xyIfRc=smuMessage(PHX_PPSMC_GetDriverIfVersion, 0, &ifv, &after);
    gPm.xyIfResp=ifv;gPm.xyIfVersion=after;
    if (xyIfRc != kIOReturnSuccess || ifv != PHX_PPSMC_Result_OK ||''')
p.write_text(a)
def build(n,name):
 sp.run(['sh',d/n/'build.sh',r/'MacKernelSDK'],check=True);k=d/n/'build'/(name+'.kext');sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True);x=k/'Contents/MacOS'/name
 old=r/('R48' if n=='bringup' else 'R54')/x.relative_to(d);imports=lambda f:set(sp.check_output(['nm','-uj',f]).split());assert not imports(x)-imports(old)
 return sp.check_output(['dwarfdump','--uuid',x],text=True).split()[1]
gpu=build('bringup','PhxBringup');idle=build('idle','PhxS0ix');print(gpu,idle)
for old in ['R48/bringup5.sh','R48/recover_vcn.sh','R55/wake/r18-power.sh']:
 p=d/P(old).name;a=(r/old).read_text().replace('C6D95BFA-799D-39DD-B3D9-8390B7E27F2E',gpu).replace('D35AB5CC-B0C7-3078-BAF3-BE03C4CE0EA5',idle);assert a.count(gpu)==1
 if p.name=='r18-power.sh':
  assert idle in a
  i=a.index(' case $mode in');j=a.index(' if [[ $mode:$sleepmode',i);a=a[:i]+''' # HPT shallow retention. Keyboard and TPDD wake are independent of PMC OS_HINT.
 hint=0;d3=0;dcn=0;vcn=0
'''+a[j:];a=a.replace('if [[ $hint == 1 ]] && pad_ready','if pad_ready').replace('debug.phx_wake_flags debug.phx_wake_stage',' '.join('debug.phx56_'+f.lower() for f in fields)+' debug.phx_pm_state debug.phx_deep_idle_wakes debug.phx_wake_flags debug.phx_wake_stage')
 p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
