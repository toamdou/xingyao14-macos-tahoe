#!/usr/bin/python3 -IB
"""On-demand VCN observations. Avoid displaying identities, media paths or pixels."""
import ctypes as c,os,re,sys,time,subprocess as sp,stat
from pathlib import Path
lib=c.CDLL(None);token=c.c_int(-1)
codecs=['','H.264','HEVC','VP9','AV1']
def unpack(raw,now):
 op=raw&15;codec=(raw>>4)&15;depth=(raw>>8)&15;w=(raw>>12)&16383;h=(raw>>26)&16383
 age=((now//250)-(raw>>40))&0xffffff
 if not(1<=op<=2 and 1<=codec<=4 and depth in (8,10) and w and h and age<=11):return
 return age*250,('DEC' if op==1 else 'ENC'),codecs[codec],w,h,depth
def fallback(now):
 try:
  fd=os.open('/Users/Shared/gpu/ctl/vcn-live',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  try:
   if not stat.S_ISREG(os.fstat(fd).st_mode):return
   m=re.match(rb'ts_ms=(\d+) op=(ENC|DEC) codec=(H\.264|HEVC|VP9|AV1) w=([1-9]\d{0,4}) h=([1-9]\d{0,4}) bd=(8|10) ',os.read(fd,256))
  finally:os.close(fd)
 except OSError:return
 if m and 0<=now-int(m[1])<=2750:return now-int(m[1]),m[2].decode(),m[3].decode(),int(m[4]),int(m[5]),int(m[6])
def meta():
 now=time.time_ns()//1000000;raw=c.c_uint64()
 a=unpack(raw.value,now) if token.value>=0 and lib.notify_get_state(token,c.byref(raw))==0 else None
 choices=[i for i in (a,fallback(now)) if i]
 return min(choices)[1:] if choices else None
def sample():
 buf=c.create_string_buffer(4096);n=c.c_size_t(len(buf))
 if lib.sysctlbyname(b'debug.phxvcn_stat',buf,c.byref(n),None,0):raise RuntimeError('VCN unavailable')
 s=buf.value.decode();nums=[]
 for key in ('vcn','stuck','submits','lost fences','longest pending','RPTR','WPTR'):
  m=re.search(r'\b'+key+r' (0x[0-9a-fA-F]+|\d+)',s)
  if not m:raise RuntimeError('unexpected VCN status')
  nums.append(int(m[1],0))
 return nums
def watch(process=None,seconds=5):
 start=prev=time.monotonic();baseline=sample()[2];last=None;since=start;reported=False;seen=set();latest=None
 while True:
  now=time.monotonic();up,stuck,count,lost,pending,r,w=sample();info=meta()
  if info and info!=latest:
   print('%s %s %dx%d %d-bit'%info,flush=True);seen.add(info[:2])
  latest=info
  if r==w or last!=(r,w):
   if reported:print('ring changed after %.2fs'%(now-since),flush=True)
   last=(r,w);since=now;reported=False
  if not reported and (stuck or (r!=w and now-since>=1)):
   print('ring stalled r=%x w=%x pending=%dms'%(r,w,pending),flush=True);reported=True
  if not up or stuck or lost:raise RuntimeError('VCN guard')
  if now-prev>=1:
   rate=(count-baseline)/(now-prev) if count>=baseline else None
   print('submits/s',round(rate,1) if rate!=None else 'reset','longest_ms',pending,flush=True);prev=now;baseline=count
  if process and process.poll()!=None:break
  if now-start>=seconds:
   if process:raise TimeoutError('codec test')
   break
  time.sleep(.05 if process else .25)
 return seen
def test():
 for op in (1,2):
  for codec in range(1,5):
   for depth in (8,10):
    raw=op|(codec<<4)|(depth<<8)|(3840<<12)|(2160<<26)|(0xffffff<<40)
    assert unpack(raw,0)==(250,['','DEC','ENC'][op],codecs[codec],3840,2160,depth)
    assert unpack(raw,2750)==None and unpack(raw,0xfffffe*250)==None
 assert unpack(0,0)==None
 print('16 codec formats and timestamp rollover passed')
if __name__=='__main__':
 lib.notify_register_check(b'com.wujie14.phxvcn.live',c.byref(token))
 try:
  test()
  if sys.argv[1:]==['--codecs']:
   root=Path(__file__).resolve().parents[4];out=root/'R33/tmp/codecs.log'
   with out.open('w') as f,sp.Popen(['/usr/bin/python3','-IB',root/'R28/codecs.py'],stdout=f,stderr=sp.STDOUT) as p:
    try:seen=watch(p,300)
    except BaseException:p.terminate();raise
    if p.wait():raise RuntimeError('codec test failed')
   missing={(op,codec) for op in ('ENC','DEC') for codec in ('H.264','HEVC','AV1')}-seen
   print('Observed',sorted(seen));print('Missing',sorted(missing))
   if missing:raise RuntimeError('incomplete codec telemetry')
  else:watch(seconds=max(1,min(int(sys.argv[1]),600)) if len(sys.argv)==2 else 5)
 finally:
  if token.value>=0:lib.notify_cancel(token)
