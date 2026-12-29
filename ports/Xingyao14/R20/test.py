from pathlib import Path as P
import tempfile,sys,os
sys.path.insert(0,str(P(__file__).resolve().parent/'package'))
import manage as m,policy as p
with tempfile.TemporaryDirectory(dir='R20/tmp') as d:
 root=P(d);c=root/'ctl';c.mkdir();m.C=c;m.D=root/'daemon';m.Y=root/'policy';m.A=root/'test.app';m.shutil.copytree('R20/before.app',m.A);before=m.files(m.A);m.D.write_text('before');m.stop=lambda:None;m.start=lambda:None
 p.change(c,{'cppc-mode':'epp 128'});m.snapshot(root/'backup')
 for v in p.PRESETS:p.change(c,p.plan('preset',v))
 for v in ['safe','board','media']:p.change(c,p.plan('sleep',v))
 m.swap(m.H/m.P('XingyaoControlCenter.app'),m.A);m.D.write_text('new');m.Y.touch();m.restore(root/'backup');assert m.files(m.A)==before and m.D.read_text()=='before' and not m.Y.exists() and (c/'cppc-mode').read_text()=='epp 128\n' and len(list(c.iterdir()))==1
 for k,v in [('sleep','127'),('clpc','invalid'),('preset','unknown')]:
  try:p.plan(k,v)
  except ValueError:continue
  raise AssertionError(k)
 print('PASS isolated snapshot, swap, restore, profiles and invalid values')
