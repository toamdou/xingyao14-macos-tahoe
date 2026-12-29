"""P916F only. Stage the AuxKC, then use the R13 backup/rollback engine."""
import sys, plistlib, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=HERE/'payload'
sys.path.insert(0,str(P))
import base
from base import require,sha,transaction,fingerprint,GPU
BACK=Path('/var/root/Xingyao-R14')
KC=Path('/Library/KernelCollections/AuxiliaryKernelExtensions.kc')
ACC=Path('/Library/Extensions/PhxAccel.kext')
PHX=Path('/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU')
VID=Path('/Library/Video/Plug-Ins')
LABEL='local.xingyao.xywake'
OLD={
 'XY74Idle.kext':'d5dc6e357f65ae96ef6b54f6a16d8e2b16660cb54994abb2ed6f933fa1f14dfa',
 'XY74Bringup.kext':'e3fe7f8e5e6839f7c043eb5e8f832ba5baec858326bc2b92ee70fc65a5b63cc3',
 'XY74Panel.kext':'da7f3ddaf84ae9e1452bf7cad83887b6931eee73ad4e747a67f66390e3b0a8eb',
 'PhxAccel.kext':'7c42688b72181aa34b2180f8175961adf41d0716a51b3da33a042fc3cebecd00',
 'NVMTLDriver.bundle':'4d25358158adb1229823bb2c2d0700f8f921dcd7d6b929727c0e7490efc4447d',
 'AMDRadeonVADriver2.bundle':'769c99e3fa56abe0cc369f3c68f79217f2758867eb27f9bf9ea25dfe0dd4e9d2',
 'PhxVADriver.bundle':'d0191aea9d1b34ef80143161afe049ec574c8a6dc95a52968bd6ef8e2fc3cc8c',
 'PhxAV1VideoDecoder.bundle':'7119d9d50c3bd62d1f16aef1cdcc6329fbc27446142a55ca404695f1802c229e',
 'bringup5.sh':'e4029931f222894163174c5a671df1b66f3a37335e1067017a001a0747fb0f53',
 'phxcppcd.sh':'26a73ff1f99ceb0a27a7a0f40a7fc3e2953d4a4617f224f33fb5dc4106251168',
 'phxboot.sh':'bcb8b86f737fa97ebba7a585e3a7057c8ad9c886a6cbdb5090017e052f34068c',
 'hdmid.sh':'64fa876ee3771eff0ff462eec49d517f95fda2bc7da2e7bbacb0f68e164bc137'}

def layout(oc,tmp):
    job=tmp/(LABEL+'.plist')
    job.write_bytes(plistlib.dumps(dict(Label=LABEL,ProgramArguments=[str(GPU/'xywake')],RunAtLoad=True,
        KeepAlive=dict(SuccessfulExit=False),ThrottleInterval=30)))
    job.chmod(0o644)
    pairs=[(GPU/f,HERE/f) for f in ('bringup5.sh','phxboot.sh','phxcppcd.sh')]
    pairs.extend([(GPU/'hdmi/hdmid.sh',HERE/'hdmid.sh'),(GPU/'xywake',P/'xywake'),
                  (Path('/Library/LaunchDaemons')/job.name,job)])
    pairs.extend((GPU/'hdmi'/f.name,f) for f in sorted((P/'hdmi').iterdir()))
    for dst in [PHX/'Native/NVMTLDriver.bundle',PHX/'PhxVADriver.bundle',PHX/'AMDRadeonVADriver2.bundle',
                PHX/'VideoPlugIns/PhxAV1VideoDecoder.bundle',VID/'PhxAV1VideoEncoder.bundle',ACC]:
        pairs.append((dst,P/dst.name))
    for f in ('XY74Idle.kext','XY74Bringup.kext','XY74Panel.kext'):
        pairs.append((oc/'Kexts'/f,P/f))
    pairs.append((KC,tmp/KC.name))
    return pairs

def inspect(kc):
    text=subprocess.check_output(['kmutil','inspect','-a','x86_64','-A',kc],text=True)
    rows={tuple(x.split()[:2]) for x in text.splitlines() if x.startswith('com.')}
    require(any(x[0]=='com.luuumi.PhxAccel' for x in rows),'PhxAccel missing')
    return rows

def stage(out):
    old=inspect(KC)
    # kmutil embeds the repository path. Restore the original before the main transaction.
    preview=[(ACC,P/ACC.name)]
    transaction(preview,BACK/'preview',False)
    try:
        subprocess.run(['kmutil','create','-n','aux','--volume-root','/','--allow-missing-kdk',
            '--kernel','/System/Library/Kernels/kernel','-B','/System/Library/KernelCollections/BootKernelExtensions.kc',
            '-S','/System/Library/KernelCollections/SystemKernelExtensions.kc','--repository',ACC.parent,
            '--repository','/Library/Apple/System/Library/Extensions','--bundle-path',ACC,'-A',out,'-z'],check=True)
    finally: transaction(preview,BACK/'preview',True)
    require(inspect(out)==old,'AuxKC inventory changed')
    require(bytes.fromhex('73baa08d0f713459a46a0599919b7e42') in out.read_bytes(),'Wrong PhxAccel in AuxKC')
    out.chmod(0o744)

def apply(oc,gpu,back,action,tmp):
    cfg=oc/'config.plist'; data=plistlib.loads(cfg.read_bytes())
    args=data['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']['boot-args'].split()
    require(set('xyphx=74 -phxfbon -xys0ix -xynodamagecopy -xyvblnosleep -xyagdctraceoff -xyoledsleep -phxs0ix_no_rsmu'.split())<=set(args),'P916F profile mismatch')
    subprocess.run([HERE/'ocvalidate',cfg],check=True)
    pairs=layout(oc,tmp); saved=back/'upgrade'
    base.RUNTIME.update({p.name:'' for p,_ in pairs if p.suffix=='.sh' or p.name=='xywake'})
    if action=='undo-upgrade':
        require(not (back/'extend').exists(),'Undo extension first')
        require(not (back/'heads').exists() and not (back/'schedule').exists(),'Undo external heads and scheduling first')
        return transaction(pairs,saved,True)
    if action=='upgrade':
        require(not saved.exists(),'Already staged')
        require(not any(Path('/var/db',f+'.pending').exists() for f in ('phxboot','vcnboot')),'GPU boot active')
        for dst,src in pairs[:-1]:
            if dst.name in OLD:
                live=dst
                if dst.is_dir(): live,=[p for p in (dst/'Contents/MacOS').iterdir() if not p.name.startswith('.')]
                require(sha(live)==OLD[dst.name],dst)
            else: require(not dst.exists() and not dst.is_symlink(),dst)
            if src.is_dir() or src.name=='xywake': subprocess.run(['codesign','--verify','--strict',src],check=True)
        stage(pairs[-1][1]); transaction(pairs,saved,False)
    try:
        rows=plistlib.loads((saved/'changes.plist').read_bytes()); require(len(rows)==len(pairs),'count')
        for i,((dst,_),row) in enumerate(zip(pairs,rows)):
            expected=row['after']
            if dst==GPU/'phxcppcd.sh' and (back/'extend').exists():
                require(sha(back/'extend/1')==expected,'Extension backup mismatch')
                expected=sha(HERE/'extension/phxcppcd.sh')
                require(sha(GPU/'vcnup/recover_vcn.sh')==sha(HERE/'extension/recover_vcn.sh'),'VCN repair mismatch')
            require(dst.name==row['file'] and fingerprint(dst)==expected,dst)
            require((fingerprint(saved/str(i)) or '')==row['before'],'Backup damaged')
            if dst.name in base.RUNTIME: require(dst.stat().st_mode&0o777==0o755,dst)
        require(inspect(KC)==inspect(saved/str(len(rows)-1)),'AuxKC mismatch')
        print('Verified live and backup',len(rows))
    except BaseException:
        if action=='upgrade': transaction(pairs,saved,True)
        raise

if __name__=='__main__':
    action=sys.argv[1]; require(action in ('upgrade','undo-upgrade','verify','schedule','sprint','eco','undo-schedule'),action)
    base.HERE=HERE; base.BACK=BACK
    if action in ('schedule','sprint','eco','undo-schedule'):
        import os,tempfile
        require(os.geteuid()==0,'administrator required')
        if action!='undo-schedule':
            subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=HERE,check=True)
            require((BACK/'extend/changes.plist').is_file() and sha(GPU/'phxcppcd.sh')==sha(HERE/'extension/phxcppcd.sh'),'R14 extension required')
            require(not any(Path('/var/db',f+'.pending').exists() for f in ('phxboot','vcnboot')),'GPU boot active')
            for key,val in [('phxs0ix_ready',1),('phxs0ix_clpc',1),('phxs0ix_choose_cpu',1),('phx_pm_state',1),('phx_hang_kills',0),('phxvcn',1)]:
                require(int(subprocess.check_output(['sysctl','-n','debug.'+key]))==val,key)
            require(int(subprocess.check_output(['sysctl','-n','debug.phxs0ix_clpc_therm_c']))>0,'No SoC temperature')
            subprocess.run(['sysctl','debug.phx_pm_race_idle_cap'],check=True)
        with tempfile.TemporaryDirectory() as tmp:
            pairs=[]
            for name,value in [('clpc',action if action in ('sprint','eco') else 'auto'),('choose-cpu','auto'),('gpu-cap','eco' if action=='eco' else 'race')]:
                src=Path(tmp)/name; src.write_text(value+'\n'); src.chmod(0o644)
                pairs.append((GPU/'ctl'/name,src))
            transaction(pairs,BACK/'schedule',action=='undo-schedule')
        sys.exit(0)
    # R13 main reserves 'upgrade' for two separate transactions.
    base.apply=lambda oc,gpu,back,unused,tmp: apply(oc,gpu,back,action,tmp)
    base.main('core' if action=='upgrade' else action)
