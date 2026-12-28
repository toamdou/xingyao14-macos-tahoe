"""Print only USB4-related PCI metadata and probe results, without device serials."""
import json, plistlib, subprocess, struct, sys
from pathlib import Path

def number(node, key):
    value = node.get(key, b'')
    return int.from_bytes(value, 'little') if isinstance(value, bytes) else value

def walk(nodes):
    if isinstance(nodes,dict):
        nodes=[nodes]
    for node in nodes:
        name = node.get('IORegistryEntryName', '')
        vendor, device = (number(node, k) for k in ('vendor-id','device-id'))
        if vendor == 0x1022 and (device in (0x1668,0x1669,0x14ef) or name in ('GP11','GP12','GP19','XHC3','XHC4')):
            bars=[]
            raw=node.get('assigned-addresses',b'')
            if isinstance(raw,bytes) and len(raw)%20==0:
                for reg,upper,lower,high,size in struct.iter_unpack('<5I',raw):
                    bars.append(dict(reg=hex(reg&255),base=hex(upper<<32|lower),length=high<<32|size))
            yield dict(name=name, pci=f'{vendor:04x}:{device:04x}',
                       bdf=node.get('pcidebug'),bars=bars,interrupts=node.get('IOInterruptControllers',[]),
                       pciInfo={k:node[k] for k in ('IOPCIHotPlug','IOPCIHPType','IOPCIExpressLinkStatus',
                           'IOPCIExpressSlotStatus','IOPCIPowerManagementCapabilities','IOPCIMSIMessageControl',
                           'IOPCIMSIMode','IOPCIACSCapabilities') if k in node},
                       path=node.get('acpi-path'), location=node.get('IORegistryEntryLocation'),
                       pciClass=f"{number(node,'class-code'):06x}",
                       pm=node.get('IOPowerManagement',{}).get('CurrentPowerState'),
                       clients=[c.get('IOObjectClass') for c in node.get('IORegistryEntryChildren',[])])
        if node.get('IOObjectClass') in ('OpenUSB4AMD','OpenUSB4') or 'AMDUSB4Stage' in node:
            row={k:v for k,v in node.items() if k.startswith('AMD') or k in (
                'Stage1_Platform','Stage2_HostRouter','Stage2_HostRouter_Status','Stage2_IRQ_Count',
                'Stage3_HR_Config','Stage4_TRP_Found','Stage5_PowerMode','Stage7_NetController',
                'Stage7_XDomain','Stage7_Paths','Stage7_RingsFail','Stage7_ApproveXDomain')}
            yield dict(row,source=name)
        yield from walk(node.get('IORegistryEntryChildren',[]))

if __name__ == '__main__':
    tree = plistlib.loads(Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else subprocess.check_output(['ioreg','-a','-l','-p','IOService']))
    print(json.dumps(list(walk(tree)),indent=2,default=str))
