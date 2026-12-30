from pathlib import Path as P
import sys,os,subprocess as sp,shutil,re,uuid
src=P(__file__).resolve().parent;base=src.parent/'R10.1/Drivers/Panel';out=P(sys.argv[1]).resolve();root=out.parent
t=out/'tmp';os.environ['TMPDIR']=str(t);sdk=root/'MacKernelSDK';lilu=t/'Lilu-master/Lilu';d=out/'panel';d.mkdir(exist_ok=True)
old=root/'R28/payload';name='XingyaoPanelBridge';k=out/'payload/XY74Panel.kext';binary=k/'Contents/MacOS'/name
binary.parent.mkdir(parents=True,exist_ok=True)
ref=old/k.name/binary.relative_to(k);acc=old/'PhxAccel.kext/Contents/MacOS/PhxAccel'
def require(x):
 if not x:raise RuntimeError('Panel baseline mismatch')
def read(*args):return sp.check_output(args,text=True)
require('MODULE_VERSION = 1.7.3;' in (lilu.parent/'Lilu.xcodeproj/project.pbxproj').read_text())
edid=(root/'私有备份/硬件/edid.bin').read_bytes();require(len(edid)==384 and edid.startswith(bytes.fromhex('00ffffffffffff004c830342')) and all(sum(edid[i:i+128])%256==0 for i in range(0,384,128)) and edid in ref.read_bytes())
(d/'panel-edid.hpp').write_text('constexpr unsigned char panelEDID[] = {'+','.join(map(str,edid))+'};\n')
for f in ('unity.cpp','Info.plist'):
 (d/f).write_text((base/f).read_text().replace('1.5.0','1.5.1'))
shutil.copy(d/'Info.plist',k/'Contents/Info.plist')
s=(base/(name+'.cpp')).read_text().replace('1.5.0 SDC','1.5.1 SDC')
uid=uuid.UUID(read('dwarfdump','--uuid',acc).split()[1]);require(str(uid)=='6e422a6a-453c-32fe-9f42-2ffd91cda46a')
syms=read('nm','-an',acc);targets=set(re.findall(r'"(__ZN8PhxAMDFB\w+)"',s));require(len(targets)==14 and all(i in syms for i in targets))
s=re.sub(r'constexpr uint8_t uuid\[\] \{[^}]+\}', 'constexpr uint8_t uuid[] {'+','.join(map(str,uid.bytes))+'}',s)
def edit(a,b):
 global s
 require(s.count(a)==1);s=s.replace(a,b)
edit('bool setBrightness(IOService *fb, uint32_t level) {','''static unsigned powerEpoch;
static bool setOnce(IOService *fb, uint32_t level, unsigned attempt, unsigned &epoch, bool &retry) {''')
edit('    if (activeFramebuffer != fb || (!oledSleep && !level)) {','''    retry=false;
    if (!attempt) epoch=powerEpoch;
    else if (epoch!=powerEpoch || activeFramebuffer!=fb || !auxBlanked || wantsBlank) {
        IOLockUnlock(panelLock);
        return false;
    }
    if (activeFramebuffer != fb || (!oledSleep && !level)) {''')
edit('    const bool ready = panelaux::readSink','''    uint8_t lanes[3]={};
    const bool sampled=resuming && access.transfer(activeSink.channel,false,0x202,lanes,3);
    const bool ready = panelaux::readSink''')
edit('    if (ok || resuming) sliderLevel = clamped;', '''    retry = resuming && !ok;
    if (ok || resuming) sliderLevel = clamped;''')
edit('    fb->setProperty("XingyaoAUXBrightnessWriteOK", ok);','''    if (resuming) {
        const unsigned bits=sampled ? (static_cast<unsigned>(lanes[0]) | (static_cast<unsigned>(lanes[1])<<8) | (static_cast<unsigned>(lanes[2])<<16)) : 0xffffffffu;
        fb->setProperty("XingyaoWakeDPCD", bits, 32);
        SYSLOG("xypanel", "native reveal epoch=%u attempt=%u lanes=%x restored=%u",epoch,attempt,bits,ok);
    }
    fb->setProperty("XingyaoAUXBrightnessWriteOK", ok);''')
edit('bool readBrightness(IOService *fb, uint32_t *level) {','''// Only PhxAMDFB backlightWrite may reveal. It owns the fresh flip and timeout.
bool setBrightness(IOService *fb, uint32_t level) {
    unsigned epoch=0;
    bool retry=false;
    for (unsigned attempt=0; attempt<3; ++attempt) {
        if (attempt) IOSleep(25);
        if (setOnce(fb,level,attempt,epoch,retry)) return true;
        if (!retry) break;
    }
    return false;
}

bool readBrightness(IOService *fb, uint32_t *level) {''')
edit('        wantsBlank = !on;', '        if (wantsBlank == on) ++powerEpoch;\n        wantsBlank = !on;')
a=s.index('    // A power notification');b=s.index('\n}',a);s=s[:a]+s[b:]
(d/(name+'.cpp')).write_text(s)
flags=f'-arch x86_64 -mmacosx-version-min=11.0 -mkernel -nostdinc -I{sdk}/Headers -I{lilu} -I{base} -DKERNEL -DKERNEL_PRIVATE -DDRIVER_PRIVATE -DAPPLE -DNeXT -DPRODUCT_NAME={name} -DMODULE_VERSION=1.5.1 -std=c++17 -fapple-kext -fno-rtti -fno-exceptions -Os -fno-builtin -fno-common -Wall'.split()
sp.run(['clang++',*flags,'-c',d/'unity.cpp','-o',d/'unity.o'],check=True)
sp.run(['clang++','-arch','x86_64','-mmacosx-version-min=11.0','-nostdlib','-Xlinker','-kext','-L'+str(sdk/'Library/x86_64'),'-lkmod','-lcc_kext',d/'unity.o','-o',binary],check=True)
sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
require(edid in binary.read_bytes());diff=set(read('nm','-uj',binary).split())-set(read('nm','-uj',ref).split());print('additional imports',diff);require(diff <= {'___stack_chk_guard','___stack_chk_fail','___bzero'} and diff <= set(read('nm','-uj',acc).split()))
print(read('dwarfdump','--uuid',binary))
