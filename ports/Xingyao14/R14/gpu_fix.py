"""Repair only the original R14 cold-start PM registration failure."""
import os, sys, tempfile, plistlib, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'payload'))
import base
from base import require,sha,fingerprint,transaction,GPU
OLD='9782f9edef5f94052b629f5bf3257ac1c41c400794f266ec037f2af123e0e97d'
BACK=Path('/var/root/Xingyao-R14')

def repair(gpu,back,status,tmp):
    manifest=back/'upgrade/changes.plist'
    rows=plistlib.loads(manifest.read_bytes())
    i,=[i for i,r in enumerate(rows) if r['file']=='phxboot.sh']
    script=gpu/'phxboot.sh'; fixed=HERE/script.name
    require(rows[i]['after']==fingerprint(script)==OLD,'Unexpected boot script')
    require(fingerprint(manifest.parent/str(i))==rows[i]['before'],'Invalid R13 backup')
    require(status.read_text().strip()=='FAIL: PM guard failed. Restore CPU config from XY74-rescue.', 'Different failure')
    enable=gpu/'phx-native-windowserver'
    require(fingerprint(enable) is None,'Unexpected WindowServer gate')
    off=[gpu/'phx-native-off',gpu/'phxboot-off']
    for p in off:
        require(not p.is_symlink() and p.is_file() and p.stat().st_size==0 and p.stat().st_uid==os.geteuid() and
                abs(p.stat().st_mtime-status.stat().st_mtime)<2,'Unrelated kill switch')
    rows[i]['after']=sha(fixed)
    updated=tmp/'changes.plist'; updated.write_bytes(plistlib.dumps(rows))
    gate=tmp/'gate'; gate.touch(); gate.chmod(0o644)
    base.RUNTIME[script.name]=''
    # Keep the boot inhibit until the new script, rollback checksum and opt-in are in place.
    paths=[(script,fixed),(manifest,updated),(enable,gate)]+[(p,tmp/'absent') for p in off]
    transaction(paths,back/'gpu-fix',False)
    print('R14 GPU repair verified. R13 rollback backup preserved.')

if __name__=='__main__':
    require(os.geteuid()==0,'Administrator required')
    os.chdir(HERE)
    subprocess.run(['/usr/bin/shasum','-a','256','-c','SHA256SUMS'],check=True,stdout=subprocess.DEVNULL)
    require(not any(Path('/var/db',k+'.pending').exists() for k in ('phxboot','vcnboot')),'Boot in progress')
    require(sha(GPU/'phxctl/phxctl')=='fd4e653e376f346736abd730c5aa679c3c71e16202471613e833a05d4b1d00be','phxctl changed')
    require(sha(GPU/'bringup5.sh')==sha(HERE/'bringup5.sh'),'bringup mismatch')
    require('"phx-build" = 78' in subprocess.check_output(['ioreg','-rc','PhxBringup','-d1'],text=True),'Build mismatch')
    status=Path('/var/log/xingyao-gpu-status.txt')
    log=Path('/var/log/phxboot.log').read_text().rsplit(' phxboot\n',1)[-1]
    require(all("unknown oid 'debug.phx_pm_"+k+"'" in log for k in ('gfxoff','cg','mode')),'Different boot failure')
    subprocess.run(['/bin/bash','-n',HERE/'phxboot.sh'],check=True)
    subprocess.run([GPU/'phxctl/phxctl','regs','0x3ac7'],check=True)
    require(subprocess.check_output(['sysctl','-n','debug.phx_pm_gfxoff','debug.phx_pm_cg','debug.phx_pm_mode'],text=True).split()==['0']*3,'Unexpected PM state')
    with tempfile.TemporaryDirectory() as tmp: repair(GPU,BACK,status,Path(tmp))
