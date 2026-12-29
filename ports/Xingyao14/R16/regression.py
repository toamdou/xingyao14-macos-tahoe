from pathlib import Path as P
import tempfile,subprocess as sp,upgrade as u
from unittest.mock import patch
s=P('bringup5.sh').read_text().split('BUILD=$(fb_number phx-build)')[1].split('if (( FB_PHYS')[0]
for b,id,size,bar,mc,ok in [(78,'x',2048,256,1,1),(82,'A5CDB962',2048,256,1,1),(82,'x',2048,256,1,0),(82,'A5CDB962',512,256,1,0),(82,'A5CDB962',2048,128,1,0),(82,'A5CDB962',2048,256,0,0),(83,'A5CDB962',2048,256,1,0)]:
 cmd=f'kmutil() {{ echo "org.drip.PhxBringup (1.0.0) {id}-"; }}\nBUILD={b} FB_SIZE={size<<20} FB_APER={bar<<20} FB_MC={mc<<39}\n'+s
 assert (sp.run(['bash','-euc',cmd],stdout=sp.DEVNULL).returncode==0)==ok
print('PASS B78 B82 UUID MC UMA BAR unknown')
s=P('recover_vcn.sh').read_text();s=s[s.index('VPS="$('):s.index('echo "=== Step 4')]
for v,d,out in [('ffffffff','','1'),('00000105','ffffffff','1'),('00000106','00000001','3'),('bad','',''),('00000105','bad','')]:
 with tempfile.TemporaryDirectory() as tmp:
  cmd='''P=mock
mock(){ case $1 in regs) read -r a < "$tmp/n"; echo $((a+1)) > "$tmp/n"; echo "0x7e02 ${vals[$a]}";; smu) echo '(OK)';; wreg) true;; esac; }
echo 0 > "$tmp/n"
vals=(0x$v 0x00000000 0x$d 0x00000001)
'''+s+'\necho "$FROM"'
  r=sp.run(['bash','-euc',cmd],env=dict(tmp=tmp,v=v,d=d),capture_output=True,text=True);assert (r.returncode==75 if not out else r.returncode==0 and r.stdout.strip().endswith(out)),r
print('PASS VCN mocked recovery')
with tempfile.TemporaryDirectory() as t:
 t=P(t);paths=[]
 for i,(_,src) in enumerate(u.layout(P('OC'))):
  dst=t/str(i);dst.write_bytes(b'before');paths.append((dst,src if i!=12 else P('upgrade.py')))
 def fail(d,s):
  if d.name=='12' and s==P('upgrade.py'):raise ValueError('injected')
  replace(d,s)
 replace=u.base.replace
 with patch.object(u.base,'replace',fail):
  try:u.transaction(paths,t/'fail',False)
  except ValueError:pass
 assert all(d.read_bytes()==b'before' for d,_ in paths)
 u.transaction(paths,t/'ok',False);u.transaction(paths,t/'ok',True);assert all(d.read_bytes()==b'before' for d,_ in paths)
print('PASS 13 targets injected failure + rollback')
