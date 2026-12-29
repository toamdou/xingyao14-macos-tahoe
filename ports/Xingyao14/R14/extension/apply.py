"""R14 incremental runtime and independent AX210 comparison profiles."""
import sys,plistlib,subprocess
from pathlib import Path
EXT=Path(__file__).resolve().parent
HERE=EXT.parent
sys.path.insert(0,str(HERE/'payload'))
import base
from base import require,sha,transaction
GUID='7C436110-AB2A-4BBB-A880-FE41995C9F82'
OLD='554a15942a922adf4a394f90feb9f11fdf70972a8152b32e48271c46d904423c'

def transform(original,mode):
    config=plistlib.loads(original); rows=config['Kernel']['Add']
    def index(name):
        i,=[i for i,row in enumerate(rows) if row['BundlePath']==name]
        return i
    if mode=='extend':
        main=index('XY74I2C.kext'); hid=index('VoodooI2CHID.kext')
        inp=index('XY74I2C.kext/Contents/PlugIns/VoodooInput.kext')
        require(main<inp<hid and all(rows[i]['Enabled'] for i in (main,inp,hid)),'I2C order')
        require(sum(x['Enabled'] and x['BundlePath'].endswith('VoodooInput.kext') for x in rows)==1,'Duplicate VoodooInput')
        rows.insert(main,rows.pop(inp))
    else:
        require(mode in ('airdrop','hotspot'),'AX210 mode')
        intel=rows[index('IntelBTPatcher.kext')]; ble=rows[index('XY74BT.kext')]
        require(intel['Enabled'] and not ble['Enabled'] and all(rows[index(n+'.kext')]['Enabled'] for n in
            ('BlueToolFixup','IntelBluetoothFirmware','XY74WiFi')),'Restore IntelBTPatcher baseline first')
        nv=config['NVRAM']['Add'][GUID]; args=nv['boot-args'].split()
        disable={'-itlawdloff','-itlawdlnollw','-itlawdlnortgshare'}
        require(disable.issubset(args) and not any(x.startswith('-btle') for x in args),'Unexpected Wi-Fi/BT arguments')
        intel['Enabled']=False; ble['Enabled']=True
        args=[x for x in args if x not in disable]+['-btleadv']
        if mode=='hotspot': args+=['-btleadvnodupfilter','-btleadvlocalkeys','-btleadvirklist']
        nv['boot-args']=' '.join(args)
    return plistlib.dumps(config,sort_keys=False)

def apply(oc,gpu,back,action,tmp):
    rollback=action.startswith('undo-'); mode=action.removeprefix('undo-')
    cfg=oc/'config.plist'; new=tmp/cfg.name
    require((back/'upgrade/changes.plist').exists(),'R14 required')
    if mode=='extend':
        require(not (back/'wireless').exists() and not (back/'schedule').exists() and not (back/'heads').exists(),'Undo profiles first')
        paths=[(gpu/'vcnup/recover_vcn.sh',EXT/'recover_vcn.sh'),(gpu/'phxcppcd.sh',EXT/'phxcppcd.sh'),(cfg,new)]
        if not rollback:
            require(sha(paths[1][0])==OLD and not paths[0][0].exists(),'Runtime mismatch')
            require(sha(gpu/'vcnup/vcn_up.sh')=='5e81cfd20f31c319212f173cc56682d35f33c9036a735e6ee9032ccaa2eea56d','VCN mismatch')
            require(sha(gpu/'phxctl/phxctl')=='fd4e653e376f346736abd730c5aa679c3c71e16202471613e833a05d4b1d00be','phxctl mismatch')
            for _,src in paths[:2]: subprocess.run(['/bin/bash','-n',src],check=True)
        base.RUNTIME['recover_vcn.sh']=''; saved=back/'extend'
    else:
        require((back/'extend').is_dir(),'Apply extension first')
        wifi=gpu/'ctl/xy101-wifi'; sharing=tmp/'sharing'
        if not rollback:
            require(wifi.read_text().strip()=='speed' and wifi.stat().st_uid==0,'Unexpected AWDL policy')
            sharing.write_text('sharing\n'); sharing.chmod(0o644)
        paths=[(cfg,new),(wifi,sharing)]; saved=back/'wireless'
    if not rollback:
        new.write_bytes(transform(cfg.read_bytes(),mode))
        subprocess.run([HERE/'ocvalidate',new],check=True)
    transaction(paths,saved,rollback)
    print('Verified',len(paths),'paths',action)

if __name__=='__main__':
    action=sys.argv[1]; require(action in ('extend','undo-extend','airdrop','hotspot','undo-wireless'),action)
    base.HERE=HERE; base.BACK=Path('/var/root/Xingyao-R14'); base.apply=apply
    base.main(action)
