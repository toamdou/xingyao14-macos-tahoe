"""Run against copies of the original private staging folders, never the live disk."""
import sys, tempfile, shutil
from pathlib import Path
from unittest.mock import patch
import update as u
import heads
from extension import apply as ext

private=Path(sys.argv[1]).resolve()
support=private/'R12-live/Support'
with tempfile.TemporaryDirectory() as d:
    t=Path(d); oc=t/'OC'; oc.mkdir(); (oc/'Kexts').mkdir()
    src=private/'efi-r13/EFI/OC'
    shutil.copy(src/'config.plist',oc)
    rom=(support/'gpu/hdmi/vbios.bin').read_bytes()
    fb={'phx-fb-mc-base':0x8000000000,'phx-fb-size':2147483648,'phx-fb-aper-len':268435456}
    heads.check_board(rom,fb)
    for key in fb:
        try: heads.check_board(rom,dict(fb,**{key:0}))
        except RuntimeError: pass
        else: raise AssertionError(key)
    for i in (1,2,3):
        candidate=t/'config.plist'; candidate.write_bytes(heads.profile((oc/'config.plist').read_bytes(),i))
        u.subprocess.run([u.HERE/'ocvalidate',candidate],check=True)
    (t/'kc').mkdir()
    u.GPU=t/'gpu'; u.PHX=t/'phx'; u.VID=t/'vid'; u.ACC=t/'PhxAccel.kext'; u.KC=t/'kc/aux.kc'
    u.KC.write_bytes(b'old'); u.BACK=t/'backup'
    orig=u.layout
    def layout(oc,tmp):
        return [(t/'jobs'/dst.name if dst.parent==Path('/Library/LaunchDaemons') else dst,new) for dst,new in orig(oc,tmp)]
    u.layout=layout
    pairs=layout(oc,t)
    for dst,new in pairs:
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.name not in u.OLD: continue
        candidates=[src/'Kexts',support,support/'phxva',u.HERE.parent/'R13',support/'gpu',support/'gpu/hdmi']
        f=next(p/dst.name for p in candidates if (p/dst.name).exists())
        u.base.copy(f,dst)
    def run(action): u.apply(oc,u.GPU,u.BACK,action,t)
    def snapshot(): return [u.fingerprint(dst) for dst,_ in pairs]
    before=snapshot()
    with patch.object(u,'inspect',return_value={'mock'}),patch.object(u,'stage',lambda p:p.write_bytes(b'new')):
        run('upgrade'); run('verify')
        for sub in ('phxctl/phxctl','vcnup/vcn_up.sh','ctl/xy101-wifi'):
            (u.GPU/sub).parent.mkdir(exist_ok=True); shutil.copy(support/'gpu'/sub,u.GPU/sub)
        original=(oc/'config.plist').read_bytes()
        ext.apply(oc,u.GPU,u.BACK,'extend',t); run('verify')
        cfg=(oc/'config.plist').read_bytes()
        for mode in ('airdrop','hotspot'):
            candidate=t/'wireless.plist'; candidate.write_bytes(ext.transform(cfg,mode))
            u.subprocess.run([u.HERE/'ocvalidate',candidate],check=True)
            obj=u.plistlib.loads(candidate.read_bytes()); args=obj['NVRAM']['Add'][ext.GUID]['boot-args'].split()
            assert '-btleadv' in args and '-itlawdloff' not in args and '-itlwmnowpa3' in args
            assert ('-btleadvlocalkeys' in args)==(mode=='hotspot')
            assert [k['BundlePath'] for k in obj['Kernel']['Add'] if k['Enabled'] and k['BundlePath'] in ('IntelBTPatcher.kext','XY74BT.kext')]==['XY74BT.kext']
        ext.apply(oc,u.GPU,u.BACK,'undo-extend',t); assert (oc/'config.plist').read_bytes()==original
        run('undo-upgrade'); assert snapshot()==before
        replace=u.base.replace
        def fault(dst,new):
            if dst==u.KC: raise OSError('injected')
            replace(dst,new)
        with patch.object(u.base,'replace',fault):
            try: run('upgrade')
            except OSError as e: assert str(e)=='injected'
            else: raise AssertionError('fault not reached')
        assert snapshot()==before
        print('PASS: upgrade, verify, rollback, failed KC publish,',len(pairs),'paths')
