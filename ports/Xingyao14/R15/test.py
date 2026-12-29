from pathlib import Path
import tempfile, shutil
from unittest.mock import patch
import install as i

with tempfile.TemporaryDirectory() as d:
    t=Path(d); old=i.HERE.parent/'R14'
    i.METAL=t/'NVMTLDriver.bundle'; i.GPU=t/'gpu'; i.BACK=t/'backup'; i.GPU.mkdir()
    shutil.copytree(old/'payload'/i.METAL.name,i.METAL)
    shutil.copy(old/'payload/xywake',i.GPU)
    shutil.copy(old/'extension/phxcppcd.sh',i.GPU)
    def check(): assert [(i.base.fingerprint(p) or '') for p,_ in i.layout()]==i.BEFORE
    check()
    with patch.object(i,'verify',side_effect=RuntimeError('injected')):
        try: i.deploy('install')
        except RuntimeError as e: assert str(e)=='injected'
        else: raise AssertionError()
    check(); i.deploy('install'); i.deploy('verify'); i.deploy('undo'); check()
    print('PASS R15 install, verify, undo, injected verification failure')
