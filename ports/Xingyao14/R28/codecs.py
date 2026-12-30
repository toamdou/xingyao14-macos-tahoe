"""Use the board's synthetic 4K VT test. Require hardware at both ends."""
import os,subprocess as sp,tempfile,re
from pathlib import Path as P
h=P(__file__).resolve().parent;os.chdir(h);os.environ['TMPDIR']=str(h/'tmp')
def stat():
 s=sp.check_output(['sysctl','-n','debug.phxvcn_stat'],text=True)
 if not s.startswith('vcn 1 stuck 0 ') or 'lost fences 0 ' not in s or sp.check_output(['sysctl','-n','debug.phx_hang_kills','debug.nvaccel_iop_fail','debug.phxfb_zc_faults']).split()!=[b'0']*3:raise RuntimeError('GPU/VCN guard')
 return int(re.search(r'submits (\d+)',s)[1])
for codec,key,vt in [('h264','avcC','H264'),('hevc','hvcC','HEVC'),('av1','av1C','AV1')]:
 with tempfile.TemporaryDirectory(dir=h/'tmp') as tmp:
  d=P(tmp);(d/'frames').mkdir()
  for name in ['sample','decode']:
   src=(h/'../R18'/(name+'.m')).read_text();assert '@"av1C"' in src
   src=src.replace('@"av1C"','@"'+key+'"')
   if name=='decode':src=src.replace('kCMVideoCodecType_AV1','kCMVideoCodecType_'+vt)
   f=d/(name+'.m');f.write_text(src)
   sp.run(['clang','-O2','-fobjc-arc','-I../R17',f,'../R19/XYAV1Discovery.c','-framework','Foundation','-framework','VideoToolbox','-framework','CoreMedia','-framework','CoreVideo','-o',d/name],check=True)
   start=stat();sp.run([d/name,codec],cwd=d,check=True,timeout=40)
   end=stat();print(codec,name,'VCN delta',end-start,flush=True)
   if end<=start:raise RuntimeError('no VCN activity')
