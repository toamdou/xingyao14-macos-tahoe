import os,subprocess as sp,pathlib
root=pathlib.Path(__file__).resolve().parent;os.chdir(root);os.environ['TMPDIR']=str(root/'tmp')
def health():
 for key,expected in [('phx_hang_kills',0),('nvaccel_iop_fail',0),('phxfb_zc_faults',0),('phx_pm_state',1)]:
  if int(sp.check_output(['sysctl','-n','debug.'+key]))!=expected:raise RuntimeError(key)
health()
for f in sorted((root/'tests').glob('test_v*')):
 log=root/'tmp'/(f.name+'.run');print(f.name,flush=True)
 with log.open('w') as out:r=sp.run([f,root/'payload/NVMTLDriver.bundle'],stdout=out,stderr=sp.STDOUT,timeout=100)
 health();print(log.read_text(errors='replace')[-260:]);r.check_returncode()
