from pathlib import Path as P
import subprocess as sp,sys,os
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R37';h=root/'R28';p=d/'postboot.py'
sp.run(['/usr/bin/python3','-IB',d/'update.py','verify'],check=True)
s=(h/'postboot.py').read_text().replace('here=P(__file__).resolve().parent',"here=P(__file__).resolve().parent.parent/'R28'").replace('local.xingyao.r28audit','local.xingyao.r37audit').replace("here/'postboot.py'","here.parent/'R37/postboot.py'").replace("here/'tmp/next-boot.log'","here.parent/'R37/tmp/next-boot.log'")
a=s.index(" audit='../R32/audit.py'");z=s.index(' for script in [audit,',a)
s=s[:a]+" audit='../R37/audit.py'\n"+s[z:];s=s.replace("'../R36/audit.py'):","'../R36/audit.py','../R37/audit.py'):")
assert 'R37/audit.py' in s and 'r28audit' not in s and s.count("here.parent/'R37/postboot.py'")==2
compile(s,str(p),'exec');p.write_text(s)
if sys.argv[1:]==['--prepare']:
 assert not (d/'tmp/next-boot.log').exists()
 sp.run(['/usr/bin/python3','-IB',p,'--prepare'],check=True)
