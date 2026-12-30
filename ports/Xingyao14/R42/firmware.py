"""Read-only inventory. Identical firmware files can be valid on multiple AMD APUs."""
from pathlib import Path as P
import hashlib,re,struct,subprocess as sp,time
D=P(__file__).resolve().parent;root=D.parent;g=P('/Users/Shared/gpu');fw=g/'fw'
def need(v,msg):
 if not v:raise RuntimeError(msg)
def read(*a):return sp.check_output(a,text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sig,rev=read('sysctl','-n','machdep.cpu.signature','machdep.cpu.microcode_version').split()
need(int(sig)==0xa70f52,'CPU');print('CPU signature',hex(int(sig)),'reported revision',rev)
topo=read(root/'R28/tmp/topology');need(list(map(int,topo.split()))==[1,3,0x1002,0x1900,0xba,0x1d05,0xe005,1,2,6,4,15,12,63,63]+[0]*17,'GPU topology');print('GPU topology verified 1002:1900, 12 CU 4 RB')
manifest=D/'firmware.sha256';headers={}
for line in manifest.read_text().splitlines():
 digest,n=line.split();p=fw/n;need(not p.is_symlink() and sha(p)==digest,n)
 b=p.read_bytes();size,hsize,major,minor,ip,sub,ucode,length,offset,crc=struct.unpack_from('<IIHHHHIIII',b)
 need(size==len(b) and 32<=hsize<=offset and offset+length<=size and n.startswith(n.split('_')[0]+f'_{ip}_{sub}_'),n)
 headers[n]=(offset,size);print(n,'header',major,minor,'ucode',hex(ucode),'SHA256 OK')
need(len(headers)==15,'inventory')
script=(g/'bringup5.sh').read_text();need('psp_13_0_4_toc.bin 256 2304' in script,'PSP TOC');loads=[]
for n,o,l,t,a in re.findall(r'^L "\$FW/(\w+\.bin)"\s+(\d+)\s+(\d+)\s+(\d+)\s+(0x[\da-fA-F]+)',script,re.M):
 loads.append((n,int(o),int(l),int(t),int(a,16)))
need(len(loads)==17,'firmware stage count');loads.append(('vcn_4_0_2.bin',256,395408,13,0x900000))
for i,(n,o,l,t,a) in enumerate(loads):
 lo,hi=headers[n];need(lo<=o<o+l<=hi and all(a+l<=b or b+sz<=a for _,_,sz,_,b in loads[:i]),n)
boot=int(re.search(r'sec = (\d+)',read('sysctl','-n','kern.boottime'))[1])
for p,expected in [(g/'fwaddr.log',loads[:-1]),(g/'vcnup/boot.log',loads[-1:])]:
 rows=[(n,int(o,16),int(l),int(t),int(a,16)) for n,o,l,t,a in re.findall(r'loadfw /Users/Shared/gpu/fw/(\w+\.bin)\[(0x\w+):\+(\d+)\] fwtype (\d+) @fwbuf\+(0x\w+) -> kr 0x00000000\s+status 0x00000000',p.read_text())]
 print(p.name,'current boot' if p.stat().st_mtime>=boot else 'previous boot',len(rows),'accepted')
 need(rows==expected,'load receipts')
 if __import__('sys').argv[1:]==['live']:need(p.stat().st_mtime>=boot,'stale receipt')
need('UVD_VERSION 0x00040002' in (g/'vcnup/boot.log').read_text(),'VCN revision')
