import tempfile, shutil, sys
from pathlib import Path
import update as u

with tempfile.TemporaryDirectory() as d:
    root=Path(d); oc=root/'OC'; gpu=root/'gpu'; back=root/'back'
    k=oc/'Kexts'; k.mkdir(parents=True); (gpu/'ctl').mkdir(parents=True)
    snapshot,r12=map(Path,sys.argv[1:])
    shutil.copy(snapshot/'config.plist',oc)
    for p in u.OLD:
        name=p.split('/')[0]
        shutil.copytree((r12 if name=='OpenUSB4.kext' else snapshot/'Kexts')/name,k/name)
    for name in u.RUNTIME: shutil.copy(r12/'gpu'/name,gpu)
    (gpu/'ctl/gpu-cap').write_text('auto\n')
    baseline=[u.fingerprint(p) for p in (oc,gpu)]
    def run(action):
        with tempfile.TemporaryDirectory() as tmp: u.apply(oc,gpu,back,action,Path(tmp))
    for action in ('core','schedule','bt','verify','undo-bt','undo-schedule','undo-core'): run(action)
    assert baseline==[u.fingerprint(p) for p in (oc,gpu)]
    original=u.replace
    def fault(dst,src):
        if dst.name=='XY74Idle.kext': raise OSError('simulated failure')
        original(dst,src)
    u.replace=fault
    try: run('core')
    except OSError as exc: assert str(exc)=='simulated failure'
    else: raise AssertionError('injection failed')
    assert baseline==[u.fingerprint(p) for p in (oc,gpu)]
    print('Round trip and failure rollback passed')
