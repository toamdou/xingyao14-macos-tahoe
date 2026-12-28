from pathlib import Path
import sys,difflib,hashlib,shutil,plistlib
if len(sys.argv)!=3: raise SystemExit("python adapt.py SOURCE_TRANC NEW_DIRECTORY")
orig,dst=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
if dst.exists():raise SystemExit("Output directory exists")
shutil.copytree(orig,dst)
shutil.copyfile(here/'XYVoice.hpp',dst/'XYVoice.hpp')
def sub(text,before,after):
 if text.count(before)!=1:raise ValueError(before)
 return text.replace(before,after)
patch=[]
for n in ['VoodooHDAEngine.h','VoodooHDAEngine.cpp','VoodooHDADevice.cpp','AppleAudioClip.cpp']:
 p=dst/n
 old=p.read_bytes().decode('latin1').replace('\r\n','\n')
 s=old
 if n.endswith('.h'):
  s=sub(s,'#include "Private.h"','#include "Private.h"\n#include "XYVoice.hpp"')
  s=sub(s,'UInt32 mVerbose;','UInt32 mVerbose;\n    XYVoice xyVoice;\n    bool xyInternal;')
 elif n=='VoodooHDAEngine.cpp':
  s=sub(s,'mChannel = channel;', '''mChannel = channel;
    xyVoice.reset();
    xyInternal = false;''')
  s=sub(s,'mVerbose = mDevice->mVerbose;', '''mVerbose = mDevice->mVerbose;
    xyInternal = mDevice->mDeviceId == 0x15e31022 && mDevice->mSubDeviceId == 0xe0051d05 &&
        mChannel && mChannel->funcGroup && mChannel->funcGroup->codec &&
        CODEC_ID(mChannel->funcGroup->codec) == 0x10ec0256 &&
        mDevice->getProperty("XYVoiceEnabled") == kOSBooleanTrue;
    setProperty("XYVoiceEligible", xyInternal);''')
  s=sub(s,'IOReturn VoodooHDAEngine::performAudioEngineStart()\n{','IOReturn VoodooHDAEngine::performAudioEngineStart()\n{\n    xyVoice.reset();')
 elif n=='VoodooHDADevice.cpp':
  s=sub(s,'setDeviceName(string);','''if (mDeviceId == 0x15e31022 && mSubDeviceId == 0xe0051d05) {
      setDeviceName("Xingyao 14 Realtek ALC256");
      setDeviceShortName("Xingyao Audio");
      setManufacturerName("Realtek");
      setDeviceModelName("ALC256 / HPT");
    } else {
    setDeviceName(string);''')
  s=sub(s,'setDeviceModelName(string);','setDeviceModelName(string);\n    }')
 else:
  key='//    floatMixBufOld = floatMixBuf2 + numSamples - base * 2;'
  s=sub(s,key,'''    if (xyInternal && mPortType == kIOAudioSelectorControlSelectionValueExternalSpeaker &&
        streamFormat->fNumChannels == 2 && streamFormat->fNumericRepresentation == kIOAudioStreamNumericRepresentationSignedInt) {
        const IOAudioSampleRate *sr = getSampleRate();
        if (sr) xyVoice.process(floatMixBuf,numSampleFrames,sr->whole);
    } else if (xyVoice.rate) xyVoice.reset();
''' +key)
 p.write_bytes(s.encode('latin1'))
 patch+=difflib.unified_diff(old.splitlines(True),s.splitlines(True),'a/'+n,'b/'+n)
(dst/'xy.patch').write_bytes(''.join(patch).encode('latin1'))
pl=plistlib.loads((dst/'Info-BL.plist').read_bytes())
person=plistlib.loads((here/'HPT.plist').read_bytes())
person['VoodooHDA']['XYVoiceEnabled']=True
pl['IOKitPersonalities']=person
(dst/'Info-BL.plist').write_bytes(plistlib.dumps(pl))
print('Patched isolated source tree. No EFI writes.')
