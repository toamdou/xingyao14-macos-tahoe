# Input is the R13 release source (947712a5), PhoenixLab target only.
from pathlib import Path as P
import os,hashlib,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R42';d=out/'usb';os.environ['TMPDIR']=str(out/'tmp')
p=d/'OpenUSB4.cpp';orig=out/'tmp/OpenUSB4.cpp.before'
if not orig.exists():shutil.copy(p,orig)
assert hashlib.sha256(orig.read_bytes()).hexdigest()=='b2f8decf99cdc02704f1f2814488bbc0daaab7f618096d917695f8bf155357ed'
s=orig.read_text();a=s.index('            fSleeping=true;phoenixRelease();');b=s.index('            fSleeping=false;',a)
s=s[:a]+'''            fSleeping=true;
            // Finish R13 teardown before asking IOPCIFamily to manage the next transition.
            // No forced PMCSR writes, USB resets, bridge power changes or runtime D3.
            bool empty=false;
            int off=0;
            if (!PE_parse_boot_argn("-xy42nod3",&off,sizeof(off)) && fPhoenixOwned && fPortCount==1 &&
                fPCIDevice && !fPCIDevice->isInactive() && !fPendingProbeMask &&
                phoenix::match(fPCIDevice->configRead32(0),fPCIDevice->configRead32(0x2c),
                    fPCIDevice->configRead32(8)>>8,fPCIDevice->getDeviceNumber(),fPCIDevice->getFunctionNumber())) {
                auto &slot=fPorts[0];
                auto bridge=slot.trpBridge;
                const bool used=slot.tunnelActive || slot.adoptedTunnel || slot.xdomainActive ||
                    slot.dsSwitchNode || fXdUp || fNetRingStarted || fPath.written || fProtocol.used || fDisplay.used;
                if (bridge && !bridge->isInactive() && slot.lane0Port==2 && slot.lane1Port==3 && !used)
                    empty=xy42::empty(slot.lastLaneState,used,bridge->configRead32(0),bridge->configRead16(0x6a),trpHasPciChildren(&slot));
            }
            fXY42Idle=false;
            phoenixRelease();
            if (empty && fXY42Idle && !fRingsStarted && !fNetRingStarted && !fPhoenixOwned && !fPCIDevice->isInactive()) {
                const auto rc=fPCIDevice->enablePCIPowerManagement(kPCIPMCSPowerStateD3);
                fXY42D3=rc==kIOReturnSuccess;
                setProperty("XY42SleepD3",fXY42D3?"requested":"denied");
            } else setProperty("XY42SleepD3","skipped");
            setProperty("AMDState","sleep");
        } else if (powerStateOrdinal && fSleeping) {
            if(fXY42D3 && fPCIDevice && !fPCIDevice->isInactive()) {
                const auto rc=fPCIDevice->enablePCIPowerManagement(kPCIPMCSPowerStateD0);
                setProperty("XY42PolicyRestored",rc==kIOReturnSuccess);
                fXY42D3=false;
            }
'''+s[b:]
s=s.replace('    fRingsStarted = false;\n\n    for(auto &cmd:fPhoenixMaps)', '    if(fPhoenix && fSleeping && fBar0Base && fRingsStarted && fPCIDevice && !fPCIDevice->isInactive()) {\n        const auto tx=readMMIO32(NHI_REG_TX_OPTIONS_BASE);\n        const auto rx=readMMIO32(NHI_REG_RX_OPTIONS_BASE);\n        fXY42Idle=tx!=~0u && rx!=~0u && phoenix::ringsIdle(tx,rx);\n    }\n    fRingsStarted = false;\n\n    for(auto &cmd:fPhoenixMaps)')
assert 'fXY42Idle=tx' in s
p.write_text('#include "idle.hpp"\n'+s);shutil.copy(src/'idle.hpp',d)
p=d/'OpenUSB4.hpp';s=p.read_text();assert s.count('bool fPhoenixPM = false;')==1
if 'bool fXY42D3' not in s:p.write_text(s.replace('bool fPhoenixPM = false;','bool fPhoenixPM = false;\n    bool fXY42D3 = false, fXY42Idle = false;'))
sp.run(['make','-B','-j4','amd-lab'],cwd=d,check=True)
k=d/'build/PhoenixLab/OpenUSB4.kext';exe=k/'Contents/MacOS/OpenUSB4';sp.run(['dwarfdump','--uuid',exe],check=True)
