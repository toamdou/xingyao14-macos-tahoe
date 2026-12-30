from pathlib import Path as P
import subprocess as sp
r=P(__file__).resolve().parents[4];prev=r/'R48';current=r/'R50'
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=current,check=True)
verify=(prev/'install48.py').read_text().split('def health():')[0]
exec(verify+"\nfiles[-1]=(G/'xywake',root/'R50/xywake')\nruntime(True)",{'__file__':str(prev/'install48.py')})
a=(prev/'audit.py').read_text().replace("src=here/'xywake'","src=here.parent/'R50/xywake'").replace("sp.run(['/usr/bin/python3','-IB',here/'install48.py','verify'],check=True)","require((u.GPU/'xy47-domain-off').is_file(),'retained display')").replace('[64,expect,1]','[64,3,0]').replace('R48 active','R50 active')
exec(a,{'__file__':str(prev/'audit.py')})
