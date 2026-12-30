"""Verify VP9 hardware output and luma on a locally generated 1080p color bars."""
import hashlib,struct,subprocess as sp,sys,os,tempfile
from pathlib import Path as P
src=P(__file__).resolve().parent;sys.path.insert(0,str(src));import video
root=src.parents[3];tmp=root/'R33/tmp';os.environ['TMPDIR']=str(tmp)
if hashlib.sha256((tmp/'ffmpeg').read_bytes()).hexdigest()!='4a4a968b98859588e98500ae25973d80a5ca5eed0724222b9f76360dcb72a001':raise RuntimeError('unexpected ffmpeg')
def guard():
 up,stuck,count,lost,*_=video.sample()
 if not up or stuck or lost or sp.check_output(['sysctl','-n','debug.phxfb_zc_faults','debug.nvaccel_iop_fail','debug.phx_hang_kills']).split()!=[b'0']*3:raise RuntimeError('GPU guard')
 return count
def build(d):
 s=(root/'R18/decode.m').read_text().replace('kCMVideoCodecType_AV1','kCMVideoCodecType_VP9').replace('3840','1920').replace('2160','1080').replace('av1C','vpcC')
 s=s.replace('atomic_fetch_add(&decoded,1);','''{
 OSType format=CVPixelBufferGetPixelFormatType(b);
 bool ten=format==kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange;
 if(!ten && format!=kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange){printf("format %x\\n",format);return;}
 if(CVPixelBufferLockBaseAddress(b,kCVPixelBufferLock_ReadOnly))return;
 void *plane=CVPixelBufferGetBaseAddressOfPlane(b,0);
 int y=ten?(*(uint16_t*)plane>>8):*(uint8_t*)plane;
 if(pts.value<0 || pts.value>=30 || CVPixelBufferGetPlaneCount(b)!=2){CVPixelBufferUnlockBaseAddress(b,kCVPixelBufferLock_ReadOnly);return;}
 char name[64];snprintf(name,sizeof name,"hw-%lld",(long long)pts.value);
 FILE *file=fopen(name,"wb");if(!file)abort();
 for(size_t i=0;i<2;i++){
  size_t stride=CVPixelBufferGetBytesPerRowOfPlane(b,i),height=CVPixelBufferGetHeightOfPlane(b,i),width=1920*(ten?2:1);
  const uint8_t *line=CVPixelBufferGetBaseAddressOfPlane(b,i);
  if(stride<width || height!=(i?540:1080))abort();
  for(size_t row=0;row<height;row++)if(fwrite(line+row*stride,1,width,file)!=width)abort();
 }
 if(fclose(file))abort();
 CVPixelBufferUnlockBaseAddress(b,kCVPixelBufferLock_ReadOnly);
 if(!pts.value)printf("output depth=%d luma=%d\\n",ten?10:8,y);
 printf("sample %lld %d\\n",(long long)pts.value,y);atomic_fetch_add(&decoded,1);
 }''')
 (d/'vp9.m').write_text(s)
 sp.run(['clang','-O2','-fobjc-arc',d/'vp9.m','-framework','Foundation','-framework','VideoToolbox','-framework','CoreMedia','-framework','CoreVideo','-o',d/'vp9'],check=True)
def run(depth,d):
 p=d/'frames';p.mkdir(exist_ok=True);profile=2 if depth==10 else 0
 ivf=tmp/f'vp9-color-{depth}.ivf'
 if not ivf.exists():
  fmt='yuv420p10le' if profile else 'yuv420p'
  with sp.Popen([tmp/'ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s','1920x1080','-r','30','-i','pipe:0','-c:v','libvpx-vp9','-profile:v',str(profile),'-deadline','realtime','-cpu-used','7','-threads','4','-lag-in-frames','0','-b:v','2M','-f','ivf',d/'clip'],stdin=sp.PIPE) as enc:
   plane=lambda y:struct.pack('<H',y*4) if profile else bytes([y]);size=1920*1080
   for i in range(30):
    y=b''.join(plane(20+(j*18+i*5)%210)*160 for j in range(12))
    u=b''.join(plane(32+(j*17+i*3)%180)*80 for j in range(12))
    v=b''.join(plane(220-(j*7+i*5)%180)*80 for j in range(12))
    enc.stdin.write(y*1080+u*540+v*540)
   enc.stdin.close()
   if enc.wait():raise RuntimeError('sample generation')
  (d/'clip').rename(ivf)
 with ivf.open('rb') as f:
  h=f.read(32);assert h[:4]==b'DKIF' and h[8:12]==b'VP90' and struct.unpack_from('<HH',h,12)==(1920,1080)
  for i in range(30):
   n,t=struct.unpack('<IQ',f.read(12));assert t==i and 0<n<4194304
   b=f.read(n);assert len(b)==n;(p/f'{i}.obu').write_bytes(b)
  assert not f.read(1)
 (p/'config').write_bytes(bytes([1,0,0,0,profile,40,(depth<<4)|2,1,1,1,0,0]))
 baseline=guard();r=sp.run([d/'vp9','supp'],cwd=d,text=True,capture_output=True,timeout=35);delta=guard()-baseline
 fmt='p010le' if profile else 'nv12'
 size=1920*1080*3//2*(2 if profile else 1)
 with sp.Popen([tmp/'ffmpeg','-loglevel','error','-i',ivf,'-pix_fmt',fmt,'-f','rawvideo','pipe:1'],stdout=sp.PIPE) as sw:
  different=[]
  for i in range(30):
   ref=sw.stdout.read(size);hw=d/f'hw-{i}'
   if len(ref)!=size or not hw.exists() or hw.read_bytes()!=ref:different.append(i)
   hw.unlink(missing_ok=True)
  if sw.stdout.read(1) or sw.wait():raise RuntimeError('software reference failed')
 print('VP9',depth,'VCN delta',delta,r.stdout.strip().splitlines()[-1:],'exact full frames',30-len(different),flush=True)
 if different:print('mismatched frames',different);return False
 return r.returncode==0 and delta>=30 and f'output depth={depth} ' in r.stdout
with tempfile.TemporaryDirectory(dir=tmp) as t:
 d=P(t);build(d);results=[run(int(n),d) for n in sys.argv[1:] or ('8','10')];sys.exit(int(not all(results)))
