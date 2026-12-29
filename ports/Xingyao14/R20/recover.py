import sys,time,os
from pathlib import Path as P
h=P(__file__).resolve().parent
sys.path.insert(0,str(h/'package'));import manage as m
if __name__=='__main__':
 os.chdir(m.H);m.run('shasum','-a','256','-c','SHA256SUMS');m.platform()
 m.check((m.B/'before.json').is_file(),'R20 baseline missing')
 m.check((m.C/'r20-sleep').read_text().strip() in ('board','safe','media'),'invalid preference')
 m.run('codesign','--verify','--strict',m.H/m.A.name)
 dest=m.B.with_name(m.B.name+'-repair-'+str(time.time_ns()));m.snapshot(dest)
 try:
  m.stop();m.pol.put(m.D,(m.H/'power.sh').read_bytes());m.D.chmod(0o755);m.pol.put(m.Y,(m.H/'policy.py').read_bytes())
  m.swap(m.H/m.A.name,m.A);m.start()
  for _ in range(15):
   time.sleep(1)
   try:m.verify();break
   except RuntimeError:continue
  else:raise RuntimeError('service did not settle')
 except BaseException:m.restore(dest);raise
