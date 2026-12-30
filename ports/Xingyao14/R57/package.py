from pathlib import Path as P
import hashlib,shutil,re
s=P(__file__).resolve().parent;r=s.parents[3];d=r/'R57';b=r/'R56';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(b/'SHA256SUMS')=='62ab03218ea74dabcb55c3b58a9a53c187a9be52f3551d3500ea9403f3a6661b'
a=(b/'install56.py').read_text();i=a.index("d=root/'R56';");j=a.index(' need(sha(G/',i)
a=a[:i]+'''d=root/'R57';B=P('/var/root/Xingyao-R57');base56=root/'R56'
need(sha(base56/'SHA256SUMS')=='62ab03218ea74dabcb55c3b58a9a53c187a9be52f3551d3500ea9403f3a6661b','R56')
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=base56,check=True,stdout=sp.DEVNULL)
bring=base56/'bringup/build/PhxBringup.kext';before=base56/'idle/build/PhxS0ix.kext';idle=d/'idle/build/PhxS0ix.kext';usb=d/'usb/build/PhoenixLab/OpenUSB4.kext'
sources=[base56/'r18-power.sh'];changes=[(G/'r18-power.sh',d/'r18-power.sh')]
def check(active):
 dst,src=changes[0]
 need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and fp(dst)==fp(src if active else sources[0]),dst)
 sp.run(['bash','-n',src],check=True)
 for k in (bring,usb,idle,panel):need(src.read_text().count(uuid(k))==1,k)
 for f in ('bringup5.sh','vcnup/recover_vcn.sh','xywake'):need(fp(G/f)==fp(base56/P(f).name),f)
'''+a[j:];a=a.replace("(k/'XY74Bringup.kext',after)","(k/'OpenUSB4.kext',usb)").replace('sources+[bring,before]','sources+[newUsb,before]').replace("('OpenUSB4',newUsb)","('XY74Bringup',bring)").replace('for i in (4,5):','for i in (1,2):').replace('paths[4:]','paths[1:]').replace('apply56','apply57').replace('undo-r56','undo-r57').replace('R56 EFI','R57 EFI').replace('R56 disk','R57 disk').replace('R56 ready','R57 ready').replace("in ('-1','1')","=='1'")
a=a.replace('def health():', '''def health():
 nodes=plistlib.loads(sp.check_output(['ioreg','-arc','OpenUSB4','-d1']))
 need(sorted(x.get('AMDControllerFunction') for x in nodes)==[5,6] and all(x.get('AMDState')=='host-router-enumerated' for x in nodes),'dual NHI')
 need(r.read('sysctl','-n','debug.phxs0ix_gpe_mask','debug.phxs0ix_ec_mods','debug.phxs0ix_lps0','debug.xy54_msfl','debug.xy24_pep','debug.phxs0ix_oshint').split()==['2048','0','0','0','1','0'],'EC policy')''')
(d/'install57.py').write_text(a)
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(p)+'  '+str(p.relative_to(d))+'\n' for f in ['install57.py','r18-power.sh','usb/build/PhoenixLab/OpenUSB4.kext','idle/build/PhxS0ix.kext'] for p in ([d/f] if (d/f).is_file() else sorted((d/f).rglob('*'))) if p.is_file()))
a=(b/'Local.command').read_text().replace(sha(b/'SHA256SUMS'),sha(seal)).replace('install56.py','install57.py');a=re.sub("echo '星耀.*", "echo '星耀 R57 · 备份 EFI，更新双 USB4 唤醒、EC 待机通知及睡眠服务。不会重启或睡眠。'",a);(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
(d/'resume.sh').write_text((b/'resume.sh').read_text().replace('install56.py','install57.py'))
shutil.copy2(b/'tmp/unlock',d/'tmp/unlock');(d/'tmp/install.plist').write_text((b/'tmp/install.plist').read_text().replace('R56','R57').replace('r56install','r57install'))
