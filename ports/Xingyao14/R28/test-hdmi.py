from pathlib import Path as P
import subprocess as sp,tempfile
for idx,(vics,scdc,mode,clk) in enumerate([([16],0,'1920x1080@60',148500),([95],0,'3840x2160@30',297000),([97],1,'3840x2160@60',594000),([97,16],0,'3840x2160@60',148500),([97],0,'',0),([],0,'',0),([16],0,'bad',0),([16],0,'short',0),([16],0,'cta',0),([97,95],1,'limited',297000)]):
 b=bytearray(128);b[:8]=bytes.fromhex('00ffffffffffff00');b[126]=1;b[127]=-sum(b)%256
 d=bytes([0x40+len(vics),*vics,0x23,9,7,7])+bytes.fromhex('66d85dc4017880')*scdc
 x=bytearray(128);x[:4]=bytes([2,3,5 if mode=='cta' else 4+len(d),64]);x[4:4+len(d)]=d;x[-1]=-sum(x)%256
 if mode=='bad':x[-1]^=1
 with tempfile.TemporaryDirectory(dir='tmp') as t:
  p=P(t);f=p/'e';f.write_bytes(b if mode=='short' else b+x);args=['--maxclk','340000'] if mode=='limited' else ([mode] if 'x' in mode else [])
  r=sp.run(['python3','-IB','payload/hdmimode.py',f,p,*args],capture_output=True,text=True);assert (r.returncode==0)==bool(clk),(idx,r.stderr)
  if clk:
   m=list(map(int,(p/'mode.txt').read_text().split()));assert m[2]==clk and 0x6000000+((m[0]+255)//256)*1024*m[1]<=0x9000000,(idx,m)
   assert (p/'audio.txt').stat().st_size>0
print('10 HDMI cases passed')
