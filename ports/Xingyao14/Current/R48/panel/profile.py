"""EDID nominal SDR profile. No measured calibration, VCGT, HDR or panel serial."""
import struct,hashlib,sys
from pathlib import Path
import numpy as np
def pack(f,*a):return struct.pack('>'+f,*a)
def fixed(xs):return b''.join(pack('i',round(x*65536)) for x in xs)
def xyz(v):return b'XYZ '+bytes(4)+fixed(v)
def mluc(s):
 b=s.encode('utf-16-be')
 return b'mluc'+bytes(4)+pack('II4sII',1,12,b'enUS',len(b),28)+b
def make(a):
 if len(a)!=384 or a[:12]!=bytes.fromhex('00ffffffffffff004c830342') or a[126]!=2 or any(sum(a[i:i+128])%256 for i in (0,128,256)):
  raise ValueError('Not a valid SDC4203 EDID')
 if a[23]==255:raise ValueError('No SDR gamma in EDID')
 xy=[(4*a[27+i]+((a[25+i//4]>>(6-2*(i%4)))&3))/1024 for i in range(8)]
 def tristim(x,y):
  if min(x,y)<=0 or x+y>=1:raise ValueError('Bad EDID coordinates')
  return np.array([x/y,1.,(1-x-y)/y])
 r,g,b,w=[tristim(*xy[i:i+2]) for i in range(0,8,2)]
 rgb=np.column_stack((r,g,b))
 d50=np.array([.9642,1,.8249])
 bradford=np.array([[.8951,.2664,-.1614],[-.7502,1.7135,.0367],[.0389,-.0685,1.0296]])
 chad=np.linalg.inv(bradford)@np.diag((bradford@d50)/(bradford@w))@bradford
 mat=chad@rgb@np.diag(np.linalg.solve(rgb,w))
 assert np.allclose(mat.sum(axis=1),d50)
 tags={b'desc':mluc('Xingyao SDC4203 OLED - EDID SDR'),b'cprt':mluc('Uncalibrated EDID estimate'),b'wtpt':xyz(d50),b'chad':b'sf32'+bytes(4)+fixed(chad.flatten())}
 for i,c in enumerate((b'r',b'g',b'b')):
  tags[c+b'XYZ']=xyz(mat[:,i])
  tags[c+b'TRC']=b'para'+bytes(8)+fixed([(a[23]+100)/100])
 hdr=bytearray(128)
 hdr[8:24]=pack('I',0x04300000)+b'mntrRGB XYZ '
 hdr[24:36]=pack('6H',2026,12,28,0,0,0)
 hdr[36:40]=b'acsp'
 hdr[68:80]=fixed(d50)
 data=hdr+pack('I',len(tags))+bytearray(12*len(tags))
 for i,(tag,v) in enumerate(tags.items()):
  data[132+12*i:144+12*i]=pack('4sII',tag,len(data),len(v))
  data+=v+bytes(-len(v)%4)
 data[0:4]=pack('I',len(data))
 data[84:100]=hashlib.md5(data).digest()
 return data
if __name__=='__main__':Path(sys.argv[2]).write_bytes(make(Path(sys.argv[1]).read_bytes()))
