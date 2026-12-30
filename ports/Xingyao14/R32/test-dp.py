from pathlib import Path as P
import sys,subprocess as sp,tempfile
root=P(sys.argv[1]).resolve(); script=root.parent/'R28/payload/hdmimode.py'
installed=P('/Users/Shared/gpu/hdmi/hdmimode.py')
assert installed.read_bytes()==script.read_bytes()
script=installed
for head in (2,3):
 for lanes,rate,vic,clk in [(1,6,16,0),(2,10,16,148500),(2,20,95,297000),(4,30,97,594000),(2,20,97,0),(4,30,0,0)]:
  b=bytearray(128);b[:8]=bytes.fromhex('00ffffffffffff00');b[126]=1;b[127]=-sum(b)%256
  x=bytearray(128);x[:10]=bytes([2,3,10,64,0x41,vic,0x23,9,7,7]);x[-1]=-sum(x)%256
  if not vic:x[-1]^=1
  with tempfile.TemporaryDirectory(dir=root/'tmp') as t:
   p=P(t);f=p/'e';f.write_bytes(b+x)
   r=sp.run(['python3','-IB',script,f,p,'--dp',str(lanes),str(rate),'--pipe',str(head),'--dp-port',str(head)],capture_output=True,text=True)
   assert (r.returncode==0)==bool(clk),(head,lanes,rate,vic,r.stderr)
   if not clk:continue
   assert int((p/'mode.txt').read_text().split()[2])==clk
   txt='\n'.join((p/('dp_'+n+'.txt')).read_text() for n in ('plane','pre','post','audio'))
   assert f'AFMT{head}' in txt
   regs={int(a[1],16):int(a[2],16) for l in txt.splitlines() if (a:=l.split()) and a[0]=='w'}
   assert regs[0x57cb+(head-2)*256]==lanes-1
   assert regs[0x57d2+(head-2)*256]==round(32768*clk/(rate*27000))
   assert not set(regs).intersection((0x5001,0x5002,0x5003,0x5004,0x5005))
print('12 DP bandwidth, EDID, pipe, lane, M/N and audio cases passed')
