from pathlib import Path as P
import subprocess as sp,os,sys
root=P(__file__).resolve().parents[4];d=root/'R39';os.chdir(root/'R28')
kext=root/'R36/bringup/build/PhxBringup.kext/Contents/MacOS/PhxBringup';uid=sp.check_output(['dwarfdump','--uuid',kext],text=True).split()[1]
old='C23E3623-64D4-355A-9F49-501E7452E314'
for n in ['bringup5.sh','r18-power.sh','vcnup/recover_vcn.sh']:
 p=P('/Users/Shared/gpu')/n;s=p.read_text();assert s.count(uid)==1 and old not in s and p.read_bytes()==(d/p.name).read_bytes(),n
text=P('checkguard.py').read_text().replace('payload/bringup5.sh','../R39/bringup5.sh').replace(old,uid)
exec(compile(text,'checkguard.py','exec'),{})
sp.run([sys.executable,'-IB',d/'repair.py','verify'],check=True)
