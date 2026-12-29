"""R15 runtime overlay. Never mutate a mapped executable in place."""
import os, sys, subprocess, tempfile, plistlib, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=HERE/'payload'
sys.path.insert(0,str(P))
import base
from base import require,sha,GPU
BACK=Path('/var/root/Xingyao-R15')
METAL=Path('/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU/Native/NVMTLDriver.bundle')
BIN='Contents/MacOS/NVMTLDriver'
V62='bd3ed5d4b54b1a1976ba0e270ffb923456f2fd420cf649844e9545cd5179b1b9'
BEFORE=['', '5f6a28bd67f8aad901915a8fc1b1d2f468d037069a7d2869a90a31a7d8bc1ba2',
 '01fd1236cde8c2ab6d5b69096b1a39f9e16d89b7896042578f151bb07e1c98d0',
 'c4d4ed47b0b5d05de827d67e111c1ad69bfe28bc5f68eff8c40dc80788960aec']

def layout():
    return [(GPU/'xy-spin.sh',HERE/'xy-spin.sh'),(GPU/'xywake',P/'xywake'),
            (GPU/'phxcppcd.sh',HERE/'phxcppcd.sh'),(METAL/BIN,P/METAL.name/BIN)]

def atomic(dst,src):
    if not src.exists():
        dst.unlink(); return
    with tempfile.TemporaryDirectory(dir=dst.parent) as d:
        f=Path(d)/dst.name
        shutil.copyfile(src,f); f.chmod(0o755)
        require(sha(f)==sha(src),dst)
        os.replace(f,dst)

def signed(p): subprocess.run(['/usr/bin/codesign','--verify','--strict',p],check=True)

def verify(paths,saved):
    records=plistlib.loads((saved/'changes.plist').read_bytes())
    require(len(paths)==len(records),'Backup count')
    for i,(dst,src) in enumerate(paths):
        row=records[i]
        require(row['file']==dst.name and row['after']==sha(src)==base.fingerprint(dst),dst)
        require(row['before']==BEFORE[i]==(base.fingerprint(saved/str(i)) or ''),'Backup mismatch')
        require(dst.stat().st_uid==os.geteuid() and dst.stat().st_mode&0o777==0o755,dst)
    signed(METAL); signed(GPU/'xywake')
    print('R15 verified: Metal v62, xywake, wake sampling, H255 CPU/GPU policy and backups')

def deploy(action):
    paths=layout(); saved=BACK/'runtime'; base.replace=atomic
    if action=='undo':
        base.transaction(paths,saved,True); signed(METAL); signed(GPU/'xywake'); return
    require(sha(P/METAL.name/BIN)==V62,'Wrong Metal version')
    if action=='verify': return verify(paths,saved)
    require(action=='install' and not saved.exists(),'Already installed')
    for (dst,src),old in zip(paths,BEFORE):
        require((base.fingerprint(dst) or '')==old,dst)
        if src.suffix=='.sh': subprocess.run(['/bin/bash','-n',src],check=True)
    signed(P/METAL.name); signed(P/'xywake'); signed(METAL)
    for sub in ('Contents/Info.plist','Contents/_CodeSignature/CodeResources'):
        require(sha(METAL/sub)==sha(P/METAL.name/sub),sub)
    base.transaction(paths,saved,False)
    try: verify(paths,saved)
    except BaseException:
        base.transaction(paths,saved,True); raise

def apply(oc,gpu,back,action,tmp):
    require(sha(oc/'Kexts/XY74Panel.kext/Contents/MacOS/XingyaoPanelBridge')=='94e41a40cca493d190143a4de918f3099ed4afe0eb23939f8d34adec3b5f19f3','Apply R14 panel fix first')
    require(sha(GPU/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','Apply R14 GPU fix first')
    require(Path('/Library/GPUBundles/NVMTLDriver.bundle').resolve()==METAL.resolve(),'Metal path')
    require((GPU/'phx-native-windowserver').is_file(),'Missing WindowServer opt-in')
    require(not any((GPU/x).exists() for x in ('phx-native-off','phxboot-off','cppc-off','ctl/r15-static')),'Existing inhibit')
    require((GPU/'ctl/gpu-cap').read_text().strip()=='auto' and not (GPU/'ctl/clpc').exists(),'Unexpected scheduling overrides')
    for label,path in [('local.phxcppcd',GPU/'phxcppcd.sh'),('local.xingyao.xywake',GPU/'xywake'),('local.phxboot',GPU/'phxboot.sh')]:
        job=plistlib.loads(Path('/Library/LaunchDaemons',label+'.plist').read_bytes())
        require(job['RunAtLoad'] and str(path) in job['ProgramArguments'],label)
    for key in ('phxs0ix_ready','phx_pm_state','phx_hang_kills','nvaccel_iop_ok'):
        n=int(subprocess.check_output(['sysctl','-n','debug.'+key]))
        require(n>0 if key=='nvaccel_iop_ok' else n==int(key!='phx_hang_kills'),key)
    print('R14 panel bridge, GPU guard, launchd and WindowServer route verified')
    deploy(action)

if __name__=='__main__':
    action=sys.argv[1]; require(action in ('install','verify','undo') and os.geteuid()==0,'Administrator required')
    require(not any(Path('/var/db',k+'.pending').exists() for k in ('phxboot','vcnboot')),'Boot in progress')
    if action=='undo': deploy(action)
    else:
        base.HERE=HERE; base.BACK=BACK; base.apply=apply
        base.main(action)
