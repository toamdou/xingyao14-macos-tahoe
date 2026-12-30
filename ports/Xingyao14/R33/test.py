from pathlib import Path as P
import sys,datetime as dt,io,contextlib,subprocess as sp
sys.path.insert(0,str(P(__file__).resolve().parent))
import events,helpers,panel,video
from unittest.mock import patch
base=dt.datetime(2026,12,1)
def check(records):return list(events.correlate((base+dt.timedelta(milliseconds=ms),kind) for ms,kind in records))
a=[(0,'off'),(121000,'on'),(122000,'match')]
assert check(a)==[]
assert check(a+[(122184,'unlocked')])[0][1:]==(121.,0,.184)
for event in ('stop','miss','request'):
 assert check(a+[(122100,event),(122184,'unlocked')])[0][-1]==None
assert check(a+[(125000,'unlocked')])[0][-1]==None
assert check(a+[(125000,'off'),(125100,'unlocked')])==[]
assert panel.link(0x17777)=='aligned' and panel.link(0x7777)=='incomplete'
video.test()
for rp,wp,expected in [(1,2,1),(1,1,0)]:
 times=iter([0.,0.,.3,.6,.91,1.22,1.55,1.87,2.1]);lines=io.StringIO()
 with patch.object(video,'sample',return_value=[1,0,1,0,0,rp,wp]),patch.object(video,'meta',return_value=None),patch.object(video.time,'monotonic',side_effect=lambda:next(times)),patch.object(video.time,'sleep'),contextlib.redirect_stdout(lines):video.watch(seconds=2)
 assert lines.getvalue().count('ring stalled')==expected
f=helpers.files['NVMTLDriver'].resolve();ino=f.stat().st_ino
for path,num,want in [(f,ino,'current'),(f,ino+1,'old inode'),(f.parents[3]/'.xy13-abc/old/Contents/MacOS/NVMTLDriver',ino-1,'old path'),(P('/other/.xy13-abc/old/Contents/MacOS/NVMTLDriver'),ino-1,'other path')]:
 with patch.object(sp,'run',return_value=sp.CompletedProcess([],0,stdout=f'i{num}\nn{path}\n')):assert helpers.classify(42)==want
print('Event correlation, four lanes, VCN ring and Metal mapping cases passed')
