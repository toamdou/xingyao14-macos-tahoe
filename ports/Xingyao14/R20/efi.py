from pathlib import Path as P
import plistlib,subprocess as sp,sys
h=P(__file__).resolve().parent
sys.path.insert(0,str(h/'package'));import manage as m
uuid=(h.parent/'R18/esp.id').read_text().strip().upper()
def info():return plistlib.loads(sp.check_output(['diskutil','info','-plist',uuid]))
d=info();dev=d['DeviceIdentifier'];m.check(d['DiskUUID'].upper()==uuid and d['Content']=='EFI' and d['TotalSize']==2383413248,'ESP mismatch')
mount=not d.get('MountPoint')
if mount:m.run('diskutil','mount','readOnly',dev)
try:
 mp=info()['MountPoint'];m.check(mp.startswith('/Volumes/'),'mount');oc=P(mp)/'EFI/OC';cfg=oc/'config.plist'
 m.check(m.sha(cfg)=='c1a96672ca37c6836a797636e65abd3be1b600842e9ca726c21eb44a2ead99bb','OC config changed')
 entries=plistlib.loads(cfg.read_bytes())['Kernel']['Add'];bins=[oc/'Kexts'/e['BundlePath']/e['ExecutablePath'] for e in entries if e['Enabled'] and e['BundlePath'].startswith('XY74') and e['ExecutablePath']]
 bins.append(P('/Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel'))
 uuids=m.read('dwarfdump','--uuid',*bins).upper();loaded=m.read('kmutil','showloaded').upper()
 for id in m.IDS[:4]:m.check(id in uuids and id in loaded,id);print(id[:8],'disk + loaded OK')
finally:
 if mount:m.run('diskutil','unmount',dev)
