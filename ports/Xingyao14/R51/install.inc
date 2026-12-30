oldIdle=root/'R47/idle/build/PhxS0ix.kext';newIdle=D/'idle/build/PhxS0ix.kext'
oldUsb=root/'R42/usb/build/PhoenixLab/OpenUSB4.kext';newUsb=D/'usb/build/PhoenixLab/OpenUSB4.kext'
bring=root/'R48/bringup/build/PhxBringup.kext';panel=root/'R48/payload/XY74Panel.kext'
flag=G/'xy47-domain-off';off=G/'vcnup/off';once=P('/var/db/xy51-media-once')
def uuid(k):
 r.u.signed(k);return r.read('dwarfdump','--uuid',next((k/'Contents/MacOS').iterdir())).split()[1]
files=[(G/n,D/P(n).name) for n in ['r18-power.sh','xywake','xy-media.sh','vcnup/vcnwake.sh']]
prior=[root/'R48/r18-power.sh',root/'R50/xywake',D/'tmp/old-media',D/'tmp/old-wake']
def runtime(active):
 need(sha(prior[2])=='0b75f9d889b68409f79056374dcaa5947fb085307ec681f7aaa717032e8084a1' and sha(prior[3])=='ef23514dbc6112acc78d0ec3bce914b25c6f4cee89218fc8b33ef7eb3a9b7f09','media baseline')
 for i,(dst,src) in enumerate(files):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and fp(dst)==fp(src if active else prior[i]),dst)
  if i==1:r.read('codesign','--verify','--strict',src)
  else:sp.run(['bash','-n',src],check=True)
 for k in [bring,panel,newIdle,newUsb]:need(uuid(k) in files[0][1].read_text(),k)
 for n in ('bringup5.sh','vcnup/recover_vcn.sh'):
  need(fp(G/n)==fp(root/'R48'/P(n).name) and uuid(bring) in (G/n).read_text(),n)
 need(sha(G/'vcnup/vcn_up.sh')=='5e81cfd20f31c319212f173cc56682d35f33c9036a735e6ee9032ccaa2eea56d' and sha(G/'vcnup/vcnboot.sh')=='84c95a8ad01c696d1d9117c81489edd6449781de78389d0ce1410fda92a2398b','VCN loaders')
 need((not flag.is_symlink() and flag.is_file() and not flag.stat().st_uid and not flag.stat().st_size),'retained flag')
