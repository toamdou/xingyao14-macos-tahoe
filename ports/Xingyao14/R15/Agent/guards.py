"""Regression fixtures for R15's current layout rejection and PanelBridge binding. Offline only."""
import hashlib,tarfile,subprocess,re
from pathlib import Path
assert __debug__
x=Path('Xingyao/ports/Xingyao14'); w=Path('Wujie/scripts/macos/build-out')
with tarfile.open('私有备份/R15回退链.tar.gz') as t:
 def payload(f):return t.extractfile('Xingyao-R14/payload/'+f).read()
 acc=payload('PhxAccel.kext/Contents/MacOS/PhxAccel');bridge=payload('XY74Panel.kext/Contents/MacOS/XingyaoPanelBridge')
 assert hashlib.sha256(acc).hexdigest()=='420b4e5f628b478002fb2604fb03676d8972c6d3967babbc9d39e58c020a2147'
 assert hashlib.sha256(bridge).hexdigest()=='94e41a40cca493d190143a4de918f3099ed4afe0eb23939f8d34adec3b5f19f3'
 script=t.extractfile('Xingyao-R14/bringup5.sh').read()
assert script==(x/'R14/bringup5.sh').read_bytes()
assert b'-phxfbon\0' in acc and b'-phxfboff\0' in acc
new=(w/'ext-display/PhxAccel.kext/Contents/MacOS/PhxAccel').read_bytes()
assert b'phxfb-boot\0' in new and b'-phxfbon\0' not in new
assert bridge[0x5030:0x5040]==bridge[0x2497:0x249f]+bridge[0x2489:0x2491]==bytes.fromhex('73baa08d0f713459a46a0599919b7e42')
assert bytes.fromhex('99a62eb54fb23dc6ab8d600d1d0eec33') not in bridge
print('PASS paired bridge and persistent takeover. Raw donor rejected.')
# Extract two pure arithmetic predicates, never source the hardware script.
text=script.decode();predicates=[]
for start in ['(BUILD !=','STRIDE <']:
 i=text.index('if (( '+start)+6;j=text.index(' )); then',i);expr=text[i:j]
 assert re.fullmatch(r'[A-Z0-9a-fx_ ()\n!*+<>=|&]+',expr)
 assert set(re.findall(r'\b[A-Z_]+\b',expr))<={'BUILD','FB_MC','FB_APER','FB_SIZE','STRIDE','BASE'}
 predicates.append(expr)
for name,change in [('B78',{}),('B82',dict(BUILD=82)),('unknown',dict(BUILD=999)),('MC',dict(FB_MC=0)),('BAR',dict(FB_APER=0)),('UMA',dict(FB_SIZE=0)),('pitch',dict(STRIDE=2879)),('overlap',dict(STRIDE=4096)),('base',dict(BASE=0))]:
 v=dict(BUILD=78,FB_MC=0x8000000000,FB_APER=0x10000000,FB_SIZE=0x80000000,STRIDE=2880,BASE=0x8000000000);v.update(change)
 r=subprocess.run(['/bin/bash','--noprofile','--norc','-uc','(( ('+predicates[0]+') || ('+predicates[1]+') ))'],env={k:str(n) for k,n in v.items()})
 assert r.returncode==(1 if name=='B78' else 0),name
 print('PASS',name,'allowed by both predicates' if r.returncode else 'rejected')
