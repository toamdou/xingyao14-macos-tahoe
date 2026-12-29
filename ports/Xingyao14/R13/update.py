"""P916F R12 incremental upgrade. No reboot, daemon reload or NVRAM writes."""
import hashlib, os, plistlib, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GPU = Path('/Users/Shared/gpu')
BACK = Path('/var/root/Xingyao-R13')
OLD = {
    'XY74Idle.kext/Contents/MacOS/PhxS0ix':'0e5ab6082582d34f4d31a01020e0fd9d998836d7771c8672df719ea6c4febe74',
    'XY74Bringup.kext/Contents/MacOS/PhxBringup':'b3dc350cddd3564553dc853a72f6e54eb7b6ceda6a521d3edf1a406fc735003d',
    'OpenUSB4.kext/Contents/MacOS/OpenUSB4':'60d194cd2b57a3de70f8fb13e533e6a16fdf010a1c22244b9ff99fc885c00d12',
}
RUNTIME = {'bringup5.sh':'2834afb27c182ddcec2bcbf34a0355882c2b8da4477fc258e68170544a058f54',
           'phxcppcd.sh':'da4302395d455db86b03b35a82f8b3d6420692bec1695e348f8fbe8be8513f43'}

def require(ok, msg):
    if not ok: raise RuntimeError(str(msg))

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def fingerprint(p):
    require(not p.is_symlink(), p)
    if not p.exists(): return None
    if p.is_file(): return sha(p)
    files={}
    for f in sorted(p.rglob('*')):
        require(not f.is_symlink(), f)
        if f.is_file() and not f.name.startswith('._'): files[str(f.relative_to(p))]=sha(f)
    return files

def copy(src,dst):
    if src.is_dir(): shutil.copytree(src,dst,copy_function=shutil.copy)
    else: shutil.copy(src,dst)
    require(fingerprint(src)==fingerprint(dst),dst)

def replace(dst,src):
    with tempfile.TemporaryDirectory(dir=dst.parent,prefix='.xy13-') as temp:
        new=Path(temp)/'new'; old=Path(temp)/'old'
        if src.exists():
            copy(src,new)
            if dst.name in RUNTIME: new.chmod(0o755)
        if dst.exists(): dst.rename(old)
        try:
            if new.exists(): new.rename(dst)
        except BaseException:
            if old.exists(): old.rename(dst)
            raise

def transaction(paths,backup,rollback):
    # Paths are fixed by this program. Never restore arbitrary paths from a manifest.
    manifest=backup/'changes.plist'
    if rollback:
        state=plistlib.loads(manifest.read_bytes())
        require(len(state)==len(paths),'Backup mismatch')
        for i,((dst,_),row) in enumerate(zip(paths,state)):
            require(dst.name==row['file'] and (fingerprint(dst) or '')==row['after'],f'Changed after install: {dst}')
            require((fingerprint(backup/str(i)) or '')==row['before'],'Backup damaged')
        paths=[(dst,backup/str(i)) for i,(dst,_) in enumerate(paths)]
        saved=Path(tempfile.mkdtemp(dir=backup))
    else:
        backup.mkdir(mode=0o700,parents=True,exist_ok=False)
        saved=backup
    done=[]; state=[]
    for i,(dst,src) in enumerate(paths):
        before=fingerprint(dst); after=fingerprint(src)
        if before is not None: copy(dst,saved/str(i))
        state.append(dict(file=dst.name,before=before or '',after=after or ''))
    (saved/'changes.plist').write_bytes(plistlib.dumps(state))
    try:
        for i,(dst,src) in enumerate(paths):
            require((fingerprint(dst) or '')==state[i]['before'],dst)
            replace(dst,src); done.append((dst,saved/str(i)))
            require((fingerprint(dst) or '')==state[i]['after'],dst)
        os.sync()
    except BaseException:
        for dst,src in reversed(done): replace(dst,src)
        raise
    if rollback: backup.rename(backup.with_name(backup.name+'-restored-'+saved.name))

def apply(oc,gpu,back,action,tmp):
    cfg=oc/'config.plist'; k=oc/'Kexts'
    data=plistlib.loads(cfg.read_bytes())
    entries=data['Kernel']['Add']
    def entry(name):
        row,=[x for x in entries if x['BundlePath']==name]
        return row
    args=data['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']['boot-args'].split()
    require(set('xyphx=74 -xys0ix -phxs0ix_no_rsmu -xyusb4cm xyusb4p1=5 xyusb4p2=5'.split())<=set(args),'R12 boot arguments missing')
    rollback=action.startswith('undo-'); group=action.removeprefix('undo-')
    if group=='verify':
        for group_name,names in [('core',[gpu/p for p in RUNTIME]+[k/p.split('/')[0] for p in OLD]),
                                 ('bt',[k/'IntelBTPatcher.kext',cfg])]:
            saved=back/group_name
            rows=plistlib.loads((saved/'changes.plist').read_bytes())
            require(len(rows)==len(names),'Manifest mismatch')
            for i,(dst,row) in enumerate(zip(names,rows)):
                require(dst.name==row['file'] and fingerprint(dst)==row['after'],dst)
                require((fingerprint(saved/str(i)) or '')==row['before'],'Backup damaged')
                print('Verified live and backup',dst.name)
        subprocess.run([HERE/'ocvalidate',cfg],check=True)
        for p in RUNTIME:
            require(sha(gpu/p)==sha(HERE/p),p)
            (gpu/p).chmod(0o755)
        return
    if group=='core':
        paths=[(gpu/p,HERE/p) for p in RUNTIME]
        for p,digest in OLD.items():
            name,exe=p.split('/',1); row=entry(name)
            require(row['Enabled'] and row['ExecutablePath']==exe,name)
            if not rollback:
                require(sha(k/p)==digest,'Unexpected live binary: '+name)
                subprocess.run(['codesign','--verify','--strict',HERE/'payload'/name],check=True)
            paths.append((k/name,HERE/'payload'/name))
        if not rollback:
            for p,digest in RUNTIME.items(): require(sha(gpu/p)==digest,p)
        else: require(not (back/'schedule').exists(),'Undo schedule first')
    elif group=='schedule':
        paths=[]
        for name,value in [('clpc','auto'),('choose-cpu','auto'),('gpu-cap','race')]:
            (tmp/name).write_text(value+'\n'); (tmp/name).chmod(0o644)
            paths.append((gpu/'ctl'/name,tmp/name))
    elif group=='bt':
        name='IntelBTPatcher.kext'; local=HERE/'bt'/name
        paths=[(k/name,local),(cfg,tmp/'config.plist')]
        if not rollback:
            require(not any(a.startswith('-btle') for a in args),'Unexpected Bluetooth flags')
            require(entry('XY74BT.kext')['Enabled'] and not entry(name)['Enabled'],'Unexpected BT layout')
            require(sha(local/'Contents/MacOS/IntelBTPatcher')=='ddef8d044500a75dba14ec8055fa65c89327069770b7a5cb95779c56dd21dc69','BT binary changed')
            require(sha(local/'Contents/Info.plist')=='7c2d8fba4a194b6691c25d90fcbd0ce4e26ee2d51c659c28cd5825536f7ce7cd','BT plist changed')
            require(not (k/name).exists() or fingerprint(k/name)==fingerprint(local),'Existing IntelBTPatcher differs')
            entry(name)['Enabled']=True; entry('XY74BT.kext')['Enabled']=False
            (tmp/'config.plist').write_bytes(plistlib.dumps(data,sort_keys=False))
            subprocess.run([HERE/'ocvalidate',tmp/'config.plist'],check=True)
    else: raise ValueError(action)
    transaction(paths,back/group,rollback)

def main(action):
    require(os.geteuid()==0,'Run from the supplied command file')
    require(os.uname().machine=='x86_64','P916F only')
    if not action.startswith('undo-'):
        require(subprocess.check_output(['sw_vers','-buildVersion']).strip()==b'25G5511c','OS changed')
        subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=HERE,check=True)
    if action=='schedule':
        for key,value in [('phxs0ix_ready',1),('phxs0ix_clpc',1),('phxs0ix_choose_cpu',1),('phx_hang_kills',0),('phx_pm_state',1)]:
            require(int(subprocess.check_output(['sysctl','-n','debug.'+key]))==value,key)
        subprocess.run(['sysctl','debug.phx_pm_race_idle_cap'],check=True)
        require((BACK/'core').exists(),'Install core and boot R13 first')
    uuid=(HERE/'esp.id').read_text().strip().upper()
    def info(): return plistlib.loads(subprocess.check_output(['diskutil','info','-plist',uuid]))
    d=info(); dev=d['DeviceIdentifier']
    require(d['DiskUUID'].upper()==uuid and d['Content']=='EFI' and d['TotalSize']==2383413248,'ESP mismatch')
    mounted=not d.get('MountPoint')
    if mounted: subprocess.run(['diskutil','mount',dev],check=True)
    try:
        mp=info()['MountPoint']; require(mp.startswith('/Volumes/'),mp)
        with tempfile.TemporaryDirectory() as tmp:
            oc=Path(mp)/'EFI/OC'
            if action=='upgrade':
                apply(oc,GPU,BACK,'core',Path(tmp))
                try: apply(oc,GPU,BACK,'bt',Path(tmp))
                except BaseException:
                    apply(oc,GPU,BACK,'undo-core',Path(tmp))
                    raise
            else: apply(oc,GPU,BACK,action,Path(tmp))
        print('完成',action,'备份目录',BACK,'未自动重启')
    finally:
        if mounted: subprocess.run(['diskutil','unmount',dev],check=True)

if __name__=='__main__': main(sys.argv[1])
