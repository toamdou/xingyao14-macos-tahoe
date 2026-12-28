import plistlib, sys
from pathlib import Path

info = plistlib.loads(Path('Info.plist').read_bytes())
name = 'OpenUSB4AMD'
bundle = 'local.xingyao.' + name
info.update(CFBundleExecutable=name, CFBundleName=name, CFBundleIdentifier=bundle,
            CFBundleShortVersionString='0.2.0', CFBundleVersion='0.2.0')
info['OSBundleLibraries'].pop('com.apple.iokit.IONetworkingFamily')
info['IOKitPersonalities'] = {name: dict(CFBundleIdentifier=bundle, IOClass=name,
    IOProviderClass='IOPCIDevice', IOPCIPrimaryMatch='0x16681022 0x16691022',
    IOPCISecondaryMatch='0xe0051d05', IOPCIClassMatch='0x0c034000&0xffffff00')}
if sys.argv[2:] == ['lab']:
    source=plistlib.loads(Path('Info.plist').read_bytes())
    entry=info['IOKitPersonalities'][name]
    entry.update(IOClass='OpenUSB4',CFBundleIdentifier=source['CFBundleIdentifier'])
    source['IOKitPersonalities']={'PhoenixLab':entry}
    info=source
Path(sys.argv[1]).write_bytes(plistlib.dumps(info))
