import plistlib, sys
from pathlib import Path

cfg, oc, rescue = map(Path, sys.argv[1:])
data = plistlib.loads(cfg.read_bytes())
guid = '7C436110-AB2A-4BBB-A880-FE41995C9F82'
nv = data['NVRAM']['Add'][guid]
args = nv['boot-args'].split()
wifi = 'itlwm_he=1 -itlawdloff -itlawdlnollw -itlawdlnortgshare -itlwmnowpa3'.split()
if [a for a in args if 'itl' in a] != wifi or 'boot-args' not in data['NVRAM']['Delete'][guid]:
    sys.exit('Wi-Fi or NVRAM layout changed. EFI left untouched.')
gpu = 'xyphx=74 -phxfbon -phxs0ix_no_rsmu phxfb2=0 phxfb3=0 phxfb4=0 -xypanel -xy120hz -xyhidpi -xyauxbrightness -xyoledsleep -xynodamagecopy -xyagdctraceoff -xyvblnosleep -phx_no_av1_cap -xys0ix'.split()
base = [a for a in args if a not in gpu + ['-phxfboff']]
if any(a.startswith(('phxfb','xyphx=','-xypaneloff','-xyoldgamma')) for a in base):
    sys.exit('Conflicting display parameters')
drivers = data['Kernel']['Add']
names = {'XY74'+s+'.kext' for s in ('Bringup','SDC4203','CPPC','Panel','XHCILagFix','Idle')}
for name in names | {'XY74WiFi.kext','XY74BT.kext'}:
    entries = [k for k in drivers if k['BundlePath']==name]
    if len(entries)!=1 or (name not in names and not entries[0]['Enabled']):sys.exit('Unexpected '+name)
if any(k['Enabled'] and k['BundlePath'] in ('XYNHI.kext','OpenUSB4.kext') for k in drivers):sys.exit('Conflicting USB4 driver')
drivers[:] = [k for k in drivers if k['BundlePath']!='OpenUSB4AMD.kext']
tables=data['ACPI']['Add']
tables[:] = [a for a in tables if a['Path']!='SSDT-XYIDLE.aml']
for k in drivers:
    if k['BundlePath'] in names:k['Enabled']=False
nv['boot-args']=' '.join(base+['-phxfboff'])
rescue.write_bytes(plistlib.dumps(data,sort_keys=False))
for k in drivers:
    if k['BundlePath'] in names:k['Enabled']=True
nv['boot-args']=' '.join(base+gpu)
tables.append(dict(Comment='P916F EC0 Q81 S0i3 trial',Enabled=True,Path='SSDT-XYIDLE.aml'))
drivers.append(dict(Arch='x86_64',BundlePath='OpenUSB4AMD.kext',Comment='P916F AMD NHI diagnostics',Enabled=True,ExecutablePath='Contents/MacOS/OpenUSB4AMD',MinKernel='25.0.0',MaxKernel='25.99.99',PlistPath='Contents/Info.plist'))
cfg.write_bytes(plistlib.dumps(data,sort_keys=False))
print('R11 Wi-Fi:', ' '.join(wifi))
