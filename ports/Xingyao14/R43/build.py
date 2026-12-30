from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R43';base=root/'R41/idle';idle=d/'idle';os.environ['TMPDIR']=str(d/'tmp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(base/'PhxS0ix.cpp')=='9f94e63254b982179b3c21ae3ac3c8bb6c270b9ae62b524705b08ce33e6f5a03'
assert sha(root/'R21/tmp/SSDT16.aml')=='8a18a62164f44a3086e21a9f0b8fd09ff550154cbb4982881fbdb4a1ed25266a'
method=(root/'R21/tmp/SSDT16.dsl').read_text().split('Method (_DSM, 4, Serialized)')[1]
assert 'Arg3' not in method and '11e00d56-ce64-47ce-837b-1f898f9aa461' in method and 'EC0.MSFL = One' in method and 'EC0.MSFL = Zero' in method
idle.mkdir(exist_ok=True)
for p in base.iterdir():
 if p.is_file():shutil.copy(p,idle)
p=idle/'PhxS0ix.cpp';s=p.read_text()
def edit(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
edit('OSArray::withCapacity(1)};', 'OSNumber::withNumber(0ull,32)}; // SSDT16 never reads Arg3. Avoid unsupported empty package.')
edit('static int xyPad=0','static int xyRc7=-1,xyRc8=-1,xyIn=-1,xyOut=-1,xyLevelIn=-1;\nstatic int xyPad=0')
edit('if(!fn) xyDsmRc=static_cast<int>(rc);','if(!fn) xyDsmRc=static_cast<int>(rc);\n    else if(fn==7) xyRc7=static_cast<int>(rc);\n    else if(fn==8) xyRc8=static_cast<int>(rc);')
edit('xyMaskLength=xyMask=xyDsmRc=-1;', 'xyRc7=xyRc8=xyIn=xyOut=xyLevelIn=-1;\n            xyMaskLength=xyMask=xyDsmRc=-1;')
edit('xyEnter=ok && xyField(ecDev,"MSFL",1)==1;', '''xyIn=xyField(ecDev,"MSFL",1);
                xyEnter=ok && xyIn==1;
                if(xyIn==1) xyLevelIn=xyField(ecDev,"KBBL",2);
                if(xyIn==0) xyArmed=false;''')
edit('xyExit=ok && xyField(ecDev,"MSFL",1)==0;', 'xyOut=xyField(ecDev,"MSFL",1);\n            xyExit=ok && xyOut==0;')
edit('mask=%x",\n                     gIrq7Quiesce','mask=%x dsm7=%08x dsm8=%08x msin=%d msout=%d kbin=%d",\n                     gIrq7Quiesce')
edit('xyDsmRc,xyMaskLength,xyMask);','xyDsmRc,xyMaskLength,xyMask,xyRc7,xyRc8,xyIn,xyOut,xyLevelIn);')
edit('if (xy41::eligible(xyBefore))','if (xy41::eligible(xyBefore) || xyBefore==0x08150800u)')
edit('xyArmed8=gFchGpioReg[8];','xyArmed8=gFchGpioReg[8];\n            if(added8 && !(xyArmed8 & xy41::wake)) xyDecision=3;')
p.write_text(s);p=idle/'Info.plist';p.write_text(p.read_text().replace('22.9.0','22.10.0'))
sp.run(['sh',idle/'build.sh',root/'MacKernelSDK'],check=True)
k=idle/'build/PhxS0ix.kext';exe=k/'Contents/MacOS/PhxS0ix';sp.run(['codesign','-fs','-',k],check=True);sp.run(['codesign','--verify','--strict',k],check=True)
def imports(path):return set(sp.check_output(['nm','-ju',path],text=True).splitlines())
extra=imports(exe)-imports(base/exe.relative_to(idle));assert not extra,extra
print(sp.check_output(['dwarfdump','--uuid',exe],text=True),sha(exe))
