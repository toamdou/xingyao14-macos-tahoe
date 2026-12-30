from pathlib import Path as P
import hashlib,os
src=P(__file__).resolve().parent;root=src.parents[3];p=root/'R28/postboot.py';b=root/'R36/tmp/postboot-r35.py'
if not b.exists():
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='9b09207d0b4b02653ab920e8e8ee2cf0582949fd25e144182d4437baf367ecd6'
 b.write_bytes(p.read_bytes())
assert hashlib.sha256(b.read_bytes()).hexdigest()=='9b09207d0b4b02653ab920e8e8ee2cf0582949fd25e144182d4437baf367ecd6'
s=b.read_text().replace(' for script in [audit,', ''' if audit=='../R35/audit.py' and P('/Users/Shared/gpu/zcperm.sh').read_bytes()==(here.parent/'R36/zcperm.sh').read_bytes():audit='../R36/audit.py'
 for script in [audit,''').replace("'../R35/audit.py'):","'../R35/audit.py','../R36/audit.py'):")
compile(s,str(p),'exec');assert s.count('../R36/audit.py')==2
scope=dict(here=p.parent,P=P,audit='../R33/audit.py')
exec('if True:\n'+s[s.index(" if audit=='../R33/audit.py':"):s.index(' for script in [audit,')],scope)
assert scope['audit']=='../R36/audit.py'
assert p.read_text() in (s,b.read_text()) and not (p.parent/'tmp/next-boot.log').exists()
t=p.with_suffix('.tmp');t.write_text(s);os.replace(t,p);print('R36 dispatch verified')
