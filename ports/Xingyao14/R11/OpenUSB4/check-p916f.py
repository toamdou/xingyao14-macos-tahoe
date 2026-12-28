"""Offline checks using an IORegistry capture and the board's ACPI dump."""
from pathlib import Path
import json, plistlib, subprocess, sys, re

capture, acpi = map(Path,sys.argv[1:])
dump=capture/'IOService.plist'
rows=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('collect-amd.py')),str(dump if dump.exists() else capture/'services.plist')]))
ssdt=(acpi/'SSDT24.dsl').read_text()
osc=(acpi/'SSDT27.dsl').read_text().lower()
assert '23a0d13a-26ab-486c-9c5f-0ffa525a575a' in osc and '0811b06e-4a27-44f9-8d60-3cbbc22e7b48' in osc
assert 'name (u4pc, 0x0f)' in osc
for index in range(2):
    def one(name):
        matches=[item for item in rows if item.get('name')==name]
        assert len(matches)==1, name
        return matches[0]
    bridge=one('GP1'+str(index+1));xhc=one('XHC'+str(index+3));nhi=one('NHI'+str(index))
    assert bridge['pci']=='1022:14ef' and bridge['location']==f'{3+index},1' and bridge['pciClass']=='060400'
    assert bridge['pciInfo']['IOPCIHotPlug'] and 'IOPCI2PCIBridge' in bridge['clients']
    assert nhi['pci']==f'1022:166{8+index}' and nhi['location']==f'0,{index+5}' and nhi['pciClass']=='0c0340'
    assert nhi['interrupts'][1]=='IOPCIMessagedInterruptController'
    assert len(nhi['bars'])==1 and nhi['bars'][0]['length']==0x80000 and nhi['bars'][0]['reg']=='0x10'
    assert 'AppleUSBXHCIPCI' in xhc['clients']
    if 'OpenUSB4AMD' in nhi['clients']:
        probe,=[r for r in rows if r.get('AMDFirmwarePort')==index+1]
        assert probe['AMDState']=='capabilities-read' and probe['AMDCaps']==3 and probe['AMDMSIIndex']==1
        assert not (probe['AMDPMCSR']&3) and probe['AMDCommand']&6==6 and probe['AMDFirmwarePolicy']==15
        assert not probe['AMDTx0Enabled'] and not probe['AMDRx0Enabled']
    for scope in [bridge['name'],'GP19.'+xhc['name']+'.RHUB.PRT2']:
        section=ssdt.split('Scope (\\_SB.PCI0.'+scope+')',1)[1].split('\n    Scope (',1)[0]
        assert re.search(r'"usb4-host-interface",\s*\\_SB.PCI0.GP19.'+nhi['name']+',',section)
        assert re.search(r'"usb4-port-number",\s*'+['One','0x02'][index],section)
    print(bridge['name'],xhc['name'],nhi['name'],nhi['bars'][0], 'verified')
print('ACPI declarations and IORegistry agree. Native control and hardware traffic remain untested.')
