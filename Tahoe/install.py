#!/usr/bin/python3
"""Xingyao P916F offline installer. Only use with a verified release ZIP."""
import argparse, atexit, fcntl, hashlib, json, os, platform, plistlib, re, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path as P

base=P(__file__).resolve().parent
parts=base/'parts'
store=P('/private/var/root/Xingyao')
gpu=P('/Users/Shared/gpu')
kc=P('/Library/KernelCollections/AuxiliaryKernelExtensions.kc')
metal=P('/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU')
nv='7C436110-AB2A-4BBB-A880-FE41995C9F82'
names={'Touch':'NativeTouchID.kext','Battery':'XYIntelBattery.kext','USB4':'OpenUSB4.kext'}
os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C',COPYFILE_DISABLE='1')

def need(ok,msg):
    if not ok: raise RuntimeError(str(msg))

def read(*cmd):return subprocess.check_output(cmd)
def run(*cmd,**kw):subprocess.run(cmd,check=True,**kw)
def plist(f):return plistlib.loads(f.read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def files(d):return {str(f.relative_to(d)):digest(f) for f in d.rglob('*') if f.is_file() and f.name!='.DS_Store'}

def verify():
    data=json.loads((base/'manifest.json').read_text())
    need(not any(f.is_symlink() for f in parts.rglob('*')),'载荷含链接')
    need(files(parts)==data['files'],'文件缺失或损坏，请重新下载 Release ZIP')
    for n,h in data['tools'].items():need(digest(base/n)==h,n)
    print('SHA-256 通过',data['release'],data['components'],flush=True)
    return set(data['components'])

def probe(chosen):
    need(platform.machine()=='x86_64' and platform.release().startswith('25.') and platform.system()=='Darwin','需要 x86_64 macOS 26.x')
    if chosen=={'App'}:return chosen
    pci=read('ioreg','-r','-c','IOPCIDevice','-d1','-w0')
    usb=plistlib.loads(read('ioreg','-a','-r','-c','IOUSBHostDevice','-d1'))
    touch=sum(x.get('idVendor')==0x2808 and x.get('idProduct')==0x1579 for x in usb)==1
    if chosen!={'Touch'}:
        need(b'H 255' in read('sysctl','-n','machdep.cpu.brand_string') and re.search(rb'pci1d05,e005[^\n]{0,48}pci1002,1900',pci),'需要星耀 P916F H 255 / 780M E005')
    if 'GPU' in chosen or ('EFI' in chosen and 'CPU' not in chosen):
        need(b'00ffffffffffff004c830342' in read('ioreg','-l','-w0'),'无法确认 SDC4203，保留现有显示配置')
    support={'Touch':touch,'USB4':all(i in pci for i in (b'pci1022,1668',b'pci1022,1669',b'pci1022,14ef')),'WiFi':b'pci8086,2725' in pci}
    for k,ok in support.items():
        if not ok and k in chosen:
            print('未检测到对应硬件，跳过',k);chosen.remove(k)
    need(chosen,'无适配设备');print('匹配',sorted(chosen));return chosen

def info(d):return plistlib.loads(read('diskutil','info','-plist',d))
def volume(request):
    if request:ids=[request]
    else:ids=plistlib.loads(read('diskutil','list','-plist','internal','physical'))['AllDisks']
    ids=[d for d in ids if re.fullmatch(r'disk\d+s\d+',d) and info(d).get('Content')=='EFI']
    need(ids,'未找到 EFI 分区')
    if len(ids)>1:
        print('多个 EFI，请选择目标。回车退出')
        for d in ids:print(d,info(d).get('VolumeName',''),info(d).get('TotalSize'))
        d=input('diskNsM > ').strip();need(d in ids,'取消')
    else:d=ids[0]
    if not info(d).get('MountPoint'):
        run('diskutil','mount','nobrowse',d);atexit.register(subprocess.call,['diskutil','unmount',d])
    i=info(d);need(i.get('MountPoint') and i.get('FilesystemType')=='msdos','需要 FAT EFI')
    return P(i['MountPoint'])/'EFI',i.get('DiskUUID') or i.get('VolumeUUID')

def personal(g):
    sn,mlb=read(base/'macserial','-m',g['SystemProductName'],'-n','1').decode().strip().split('|')
    need(sn.strip() and mlb.strip(),'macserial')
    g.update(SystemSerialNumber=sn.strip(),MLB=mlb.strip(),ROM=b'\x02'+os.urandom(5),SystemUUID=str(uuid.uuid4()).upper())

def configure(tmp,efi,chosen):
    cfg=efi/'OC/config.plist';old=plist(cfg) if cfg.exists() else None
    if old:
        need(old['Misc']['Security']['Vault']=='Optional' and not any((efi/'OC'/s).exists() for s in ['vault.plist','vault.sig']),'不改动 Vault')
        raw=(efi/'OC/OpenCore.efi').read_bytes()
        need(hashlib.sha256(raw).hexdigest() in json.loads((base/'manifest.json').read_text())['opencore'],'需要本套或官方 OpenCore 1.0.8 x64')
        need(not old['Misc']['Security']['EnablePassword'],'请保留带密码的独立引导配置')
    if 'EFI' in chosen:
        shutil.copytree(parts/'EFI/EFI',tmp)
        p=plist(tmp/'OC/config.plist');g=p['PlatformInfo']['Generic']
        if old:
            orig=old['PlatformInfo']['Generic'];need(orig['SystemProductName']==g['SystemProductName'],'请使用 --export 分开制作 EFI')
            need(any(x['BundlePath']=='XY74Bringup.kext' for x in old['Kernel']['Add']),'未知引导布局，请先使用 --export')
            for k in ['SystemSerialNumber','SystemUUID','MLB','ROM']:
                need(orig[k],k);g[k]=orig[k]
            for key in ['Boot','Entries','BlessOverride','Security']:p['Misc'][key]=old['Misc'][key]
            p['UEFI']['APFS']=old['UEFI']['APFS']
            p['NVRAM']['Add'][nv]['csr-active-config']=old['NVRAM']['Add'][nv]['csr-active-config']
            prev=old['NVRAM']['Add'][nv]['boot-args'].split();args=p['NVRAM']['Add'][nv]['boot-args'].split()
            keys={a.split('=')[0] for a in args};args.extend(a for a in prev if a.split('=')[0] not in keys and a not in ('-phxfboff','-itlawdloff','-itlawdlnollw','-itlawdlnortgshare'))
            p['NVRAM']['Add'][nv]['boot-args']=' '.join(args)
        else:
            need(not (efi/'OC').exists() and not (efi/'BOOT').exists(),'已有其他引导器，请导出到独立 EFI');personal(g)
        for key,entries in [('Touch',[names['Touch']]),('USB4',[names['USB4']]),('WiFi',['XY74WiFi.kext','XY74BT.kext','IntelBluetoothFirmware.kext','BlueToolFixup.kext'])]:
            if key not in chosen:
                for x in p['Kernel']['Add']:
                    if x['BundlePath'] in entries:x['Enabled']=False
    else:
        need(old,'先安装 OpenCore');p=old;rows=p['Kernel']['Add'];tmp.mkdir()
        for key in sorted(chosen & names.keys()):
            n=names[key];src=parts/key/'Kexts'/n
            shutil.copytree(src,tmp/'OC/Kexts'/n)
            rows[:]=[x for x in rows if x['BundlePath']!=n]
            active=[x['BundlePath'] if x['Enabled'] else '' for x in rows]
            for dep,minimum in {'Battery':[('Lilu','1.7.3'),('VirtualSMC','1.3.9')],'Touch':[('Lilu','1.6.0')]}.get(key,[]):
                current=plist(efi/'OC/Kexts'/(dep+'.kext')/'Contents/Info.plist')['CFBundleVersion']
                need(version(current)>=version(minimum),dep+' 需要 '+minimum+' 或更高版本')
            idx=len(rows)
            if key=='Touch':idx=active.index('Lilu.kext')+1
            if key=='Battery':
                idx=active.index('SMCBatteryManager.kext');need(active.index('Lilu.kext')<active.index('VirtualSMC.kext')<idx,'Lilu / VirtualSMC 顺序')
            rows.insert(idx,plist(parts/key/'entry.plist'))
            args=p['NVRAM']['Add'][nv]['boot-args'].split()
            for arg in {'USB4':['-xyusb4cm','xyusb4p1=5','xyusb4p2=5'],'Battery':['-xychargeprobe','-xychargewrite']}.get(key,[]):
                if not any(x.split('=')[0]==arg.split('=')[0] for x in args):args.append(arg)
            p['NVRAM']['Add'][nv]['boot-args']=' '.join(args)
    if 'CPU' in chosen:cpu_profile(p)
    out=tmp/'OC/config.plist';out.write_bytes(plistlib.dumps(p,sort_keys=False));run(base/'ocvalidate',out)

def cpu_profile(p):
    args=p['NVRAM']['Add'][nv]
    drop=('xyphx=','phxfb','phxdebug=','-phx','-xypanel','-xy120hz','-xyhidpi','-xyauxbrightness','-xyoledsleep','-xynodamagecopy','-xyagdctraceoff','-xyvblnosleep','-xys0ix','-xycharge')
    args['boot-args']=' '.join([a for a in args['boot-args'].split() if not a.startswith(drop)]+['-phxfboff'])
    for x in p['Kernel']['Add']:
        if x['BundlePath'] in {'XY74'+s+'.kext' for s in ('Bringup','SDC4203','CPPC','Panel','XHCILagFix','Idle')}:x['Enabled']=False
    for x in p['ACPI']['Add']:
        if x['Path']=='SSDT-XYIDLE.aml':x['Enabled']=False
    p['Kernel']['Block']=[dict(Arch='x86_64',Comment='CPU debug - block PhxAccel',Enabled=True,Identifier='com.luuumi.PhxAccel',MaxKernel='25.99.99',MinKernel='25.0.0',Strategy='Disable')]

def remove(f):
    if f.is_symlink() or f.is_file():f.unlink()
    elif f.is_dir():shutil.rmtree(f)

def version(s):return tuple(map(int,re.findall(r'\d+',str(s))))

def check_version(f,src):
    if not f or f.name!='Info.plist' or not f.exists():return
    old,new=plist(f),plist(src)
    if 'CFBundleVersion' in new:
        need(old.get('CFBundleIdentifier')==new.get('CFBundleIdentifier'),'组件冲突 '+str(f))
        need(version(old.get('CFBundleVersion',''))<=version(new['CFBundleVersion']),'保留更高版本 '+str(f))

def safe(f):
    for d in f.parents:
        need(not d.is_symlink(),d)
        if d.exists() and (d==gpu or gpu in d.parents):need(d.stat().st_uid==0 and not d.stat().st_mode&0o022,d)

def replace(f,src):
    safe(f);f.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=f.parent) as temp:
        new=P(temp)/'new'
        if src.is_symlink():new.symlink_to(os.readlink(src))
        elif src.is_dir():shutil.copytree(src,new,symlinks=True);need(files(src)==files(new),src)
        else:shutil.copyfile(src,new);new.chmod(src.stat().st_mode&0o755);need(digest(src)==digest(new),src)
        if f.exists() or f.is_symlink():f.rename(P(temp)/'old')
        new.rename(f)

def undo(b,efi):
    for i,path in reversed(list(enumerate(json.loads((b/'paths.json').read_text())))):
        f=efi/path[1:] if path.startswith('@') else P(path);safe(f);src=b/str(i)
        if src.exists() or src.is_symlink():replace(f,src)
        else:remove(f)
    (b/'restored').touch();print('已还原',b)

def targets(chosen,tmp):
    for key in sorted(chosen-{'EFI','WiFi'}):
        root=parts/key
        for f in sorted(root.rglob('*')):
            rel=f.relative_to(root)
            if rel.parts[0] not in ('Users','usr','Applications','Library'):continue
            if any(P(a).suffix in ('.bundle','.kext','.driver','.app') for a in rel.parts[:-1]):continue
            if f.is_dir() and f.suffix not in ('.bundle','.kext','.driver','.app'):continue
            dest=P('/')/rel
            if dest.parent==gpu/'ctl' and dest.exists() and dest.name!='xy-fir.bin':continue
            if f.suffix=='.bundle':
                loc=metal/('Native' if f.name=='NVMTLDriver.bundle' else 'VideoPlugIns' if 'AV1' in f.name else '')/f.name
                yield loc,f
                if 'Encoder' not in f.name:
                    f=tmp/f.name;f.symlink_to(loc)
            yield dest,f

def install(opt,chosen):
    need(os.geteuid()==0,'需要管理员权限');os.umask(0o022);store.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=(store/'lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if opt.undo:
        need(re.fullmatch('[0-9a-f]{12}',opt.undo),'备份编号错误');b=store/opt.undo;ident=json.loads((b/'esp').read_text());efi=None
        if ident:
            efi,d=volume(opt.esp);need(d==ident,'EFI 分区不匹配')
        need(not (b/'restored').exists(),'已还原');undo(b,efi);return
    if 'GPU' in chosen:
        need(b'disabled' in read('csrutil','status'),'此 GPU 方案需要已关闭 SIP，安装器不会修改系统安全策略')
        need(not any(P('/private/var/db',x+'.pending').exists() for x in ['phxboot','vcnboot']),'启动保护中')
        need(not (gpu/'phxboot-off').exists(),'GPU 处于保护停用状态')
    with tempfile.TemporaryDirectory(dir=store) as work:
        tmp=P(work);efi=ident=None;boot=tmp/'EFI'
        if chosen & {'EFI','Battery','USB4','Touch'}:
            efi,ident=volume(opt.esp);need(ident,'无法识别分区');configure(boot,efi,chosen)
        changes=list(targets(chosen,tmp))
        if 'Touch' in chosen and (parts/'Touch').is_dir():
            pam=P('/private/etc/pam.d/sudo_local');sudo=pam.with_name('sudo').read_text()
            if not pam.exists() and not pam.is_symlink() and 'sudo_local' in sudo and 'pam_opendirectory.so' in sudo:
                src=tmp/'sudo_local';src.write_text('auth sufficient pam_tid.so\n');src.chmod(0o444);changes.append((pam,src))
        if 'GPU' in chosen:changes.append((kc,None))
        if efi:
            if 'EFI' in chosen and not (efi/'OC').exists():changes.extend((efi/x,boot/x) for x in ['OC','BOOT'])
            else:
                for f in boot.rglob('*'):
                    if not f.is_file() or f.name=='config.plist':continue
                    target=efi/f.relative_to(boot)
                    if not target.is_file() or digest(f)!=digest(target):changes.append((target,f))
                changes.append((efi/'OC/config.plist',boot/'OC/config.plist'))
        b=store/uuid.uuid4().hex[:12];b.mkdir(mode=0o700);paths=[]
        for i,(f,src) in enumerate(changes):
            if src and not src.is_symlink():
                if src.is_dir():
                    for item in src.rglob('Info.plist'):check_version(f/item.relative_to(src),item)
                else:check_version(f,src)
            safe(f);paths.append('@'+str(f.relative_to(efi)) if efi and efi in f.parents else str(f))
            if f.exists() or f.is_symlink():run('/bin/cp','-a',f,b/str(i))
        (b/'esp').write_text(json.dumps(ident));(b/'paths.json').write_text(json.dumps(paths));print('回退命令 bash Install.command --undo',b.name,flush=True)
        try:
            for f,src in changes:
                if f==kc:run('/bin/bash',gpu/'kinst.sh',env=dict(os.environ,BK=str(b)))
                else:replace(f,src)
            os.sync() if hasattr(os,'sync') else run('sync')
        except BaseException:
            undo(b,efi);raise
        print('写入完成。请保留救援启动盘并手动重启，重启后检查实际加载。')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--esp');group=parser.add_mutually_exclusive_group()
    for n in ['check','probe']:group.add_argument('--'+n,action='store_true')
    group.add_argument('--export',type=P);group.add_argument('--undo');opt=parser.parse_args();chosen=verify()
    if opt.check:return
    if opt.export:
        need('EFI' in chosen and not opt.export.exists(),'需要 EFI 包及不存在的新目录')
        with tempfile.TemporaryDirectory(dir=opt.export.parent) as td:
            stage=P(td)/'EFI';configure(stage,opt.export,chosen);stage.rename(opt.export)
        return
    if not opt.undo:chosen=probe(chosen)
    if not opt.probe:install(opt,chosen)

if __name__=='__main__':main()
