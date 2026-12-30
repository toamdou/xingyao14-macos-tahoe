from pathlib import Path as P
import subprocess as sp,shutil,os,re
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R48';os.environ['TMPDIR']=str(d/'tmp');sdk=root/'MacKernelSDK'
for n in ('bringup','amd'):shutil.copytree(root/'R40'/n,d/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns('build'))
p=d/'bringup/PhxBringup.cpp';a=p.read_text();i=a.index('    const bool dcnCold =');j=a.index('    if (!dcnCold)',i)
a=a[:i]+'''    // On the HPT, 392d is zero even with a running panel. Preserve a
    // retained pipe only when VM, DET and both timing totals agree.
    const bool dcnCold = rreg(0x3935)!=0x8000 || rreg(0x3936)!=0x807f ||
        rreg(0x3937)!=0x800 || (rreg(0x397b)&0xffff)!=0x303 ||
        rreg(0x4fea)!=3079 || rreg(0x4fef)!=1919;
    if (pci) pci->setProperty("XY48Cold",dcnCold);
'''+a[j:];i=a.index('void PhxBringup::dcnS0i3Wake()');j=a.index('    if (app & 0x80u)',i)
a=a[:i]+a[i:j].replace('0x04u, 600u','0x04u, 738u').replace('0x06u, 600u','0x06u, 738u').replace('Freq(600 MHz)','Freq(738 MHz)')+a[j:];p.write_text(a)
sp.run(['sh',d/'bringup/build.sh',sdk],check=True)
k=d/'bringup/build/PhxBringup.kext';sp.run(['codesign','-fs','-',k],check=True)
# Build from the R32 source generator with private EDID kept local.
t=(src.parent/'R32/panel.py').read_text().replace("base=src.parent/'R10.1/Drivers/Panel'", "base=src.parent/'R10.1/Drivers/Panel'").replace("lilu=t/'Lilu-master/Lilu'","lilu=root/'R32/tmp/Lilu-master/Lilu'").replace('1.5.1','1.6.0')
t=t.replace("(d/(name+'.cpp')).write_text(s)",'''exec((src/'panel.py').read_text())
(d/(name+'.cpp')).write_text(s)''');t=t.replace('src=P(__file__).resolve().parent;', 'src=P('+repr(str(src))+');')
(d/'tmp/panelbuild.py').write_text(t)
sp.run(['python3','-IB',d/'tmp/panelbuild.py',d],check=True)
def uuid(k):
 exe,=(k/'Contents/MacOS').iterdir();return sp.check_output(['dwarfdump','--uuid',exe],text=True).split()[1]
for n in ('r18-power.sh','bringup5.sh','recover_vcn.sh'):
 a=(root/('R47' if n=='r18-power.sh' else 'R40')/n).read_text();assert a.count('FACC3713-9AC0-3607-8547-51404B6F8D89')==1
 a=a.replace('FACC3713-9AC0-3607-8547-51404B6F8D89',uuid(k)).replace('F0FD71ED-8E12-30C7-BAD1-664D12FC0900',uuid(d/'payload/XY74Panel.kext'))
 if n=='r18-power.sh':
  a=a.replace('  if [[ $dcn == 127 ]];then\n','  if [[ $dcn == 127 ]];then\n   ioreg -rc PhxAMDFB -d1 -w0 | grep -q \'"XY48Panel" = Yes\' || dcn=3\n')
 (d/n).write_text(a);(d/n).chmod(0o755);sp.run(['bash','-n',d/n],check=True)
