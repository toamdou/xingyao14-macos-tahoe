"""Read PCI identities and published power states only. No config-space writes."""
import plistlib,subprocess as sp
rows=plistlib.loads(sp.check_output(['ioreg','-arc','IOPCIDevice','-d1']))
for x in rows:
 def number(k):return int.from_bytes(x.get(k,b''),'little')
 dev=number('device-id')
 if number('vendor-id')!=0x1022 or dev not in [0x1668,0x1669,0x15b9,0x15ba,0x15c0,0x15c1]:continue
 pm=x.get('IOPowerManagement',{});print(x.get('IORegistryEntryName'),f'1022:{dev:04x}', 'IOKit power',pm.get('CurrentPowerState','unknown'),'max',pm.get('MaxPowerState','unknown'))
for k in ['phxs0ix_sleeps','phxs0ix_s0i3_last_us','phxs0ix_blockers','xy24_usb','xy24_entered','xy24_exited']:
 print(sp.check_output(['sysctl','debug.'+k],text=True).strip())
