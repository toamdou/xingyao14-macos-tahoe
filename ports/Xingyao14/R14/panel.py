"""P916F panel bridge 1.5.0 and PhxAccel 73BAA08D only."""
from pathlib import Path
import hashlib, plistlib, struct, subprocess, sys
HERE=Path(__file__).resolve().parent
P=HERE/'payload'
K=P/'XY74Panel.kext'
EXE='Contents/MacOS/XingyaoPanelBridge'
OLD=bytes.fromhex('f4b031b3e1ea3c0fb1e567697758697d')
NEW=bytes.fromhex('73baa08d0f713459a46a0599919b7e42')
FAILED='61885ab5e1ad793c2aff9a520114edde9be99b79f65f108a571fd295d119aa3b'
def need(ok,msg):
    if not ok: raise ValueError(msg)

def build():
    b=(K/EXE).read_bytes()
    need(hashlib.sha256(b).hexdigest()=='da7f3ddaf84ae9e1452bf7cad83887b6931eee73ad4e747a67f66390e3b0a8eb','Expected stock bridge')
    # verifiedPhxAccel materializes uuid[8:16] then uuid[0:8] on the stack.
    for part,repl in ((OLD[:8],NEW[:8]),(OLD[8:],NEW[8:])):
        need(b.count(part)==2,'Unexpected UUID references')
        b=b.replace(part,repl)
    (K/EXE).write_bytes(b)

def validate(b,acc):
    off=32; ids=[]
    for _ in range(struct.unpack_from('<I',acc,16)[0]):
        cmd,size=struct.unpack_from('<II',acc,off)
        if cmd==27: ids.append(acc[off+8:off+size])
        off+=size
    need(ids==[NEW],'Unexpected PhxAccel LC_UUID')
    need(b[0x2487:0x2489]==b'\x48\xb8' and b[0x2491:0x2497]==bytes.fromhex('488945f848b8') and b[0x249f:0x24a3]==bytes.fromhex('488945f0'),'Unexpected stack stores')
    need(b[0x2497:0x249f]+b[0x2489:0x2491]==ids[0] and b[0x5030:0x5040]==ids[0],'Runtime or constant UUID mismatch')
    need(OLD[:8] not in b and OLD[8:] not in b,'Stale reference')

def check():
    for k in (K,P/'PhxAccel.kext'): subprocess.run(['codesign','--verify','--strict',k],check=True)
    validate((K/EXE).read_bytes(),(P/'PhxAccel.kext/Contents/MacOS/PhxAccel').read_bytes())
    print('PanelBridge runtime UUID and PhxAccel verified')

def apply(oc,gpu,back,action,tmp):
    import base
    check()
    dst=oc/'Kexts'/K.name
    manifest=back/'upgrade/changes.plist'
    rows=plistlib.loads(manifest.read_bytes())
    i,=[j for j,r in enumerate(rows) if r['file']==K.name]
    need(base.sha(dst/EXE)==FAILED and base.fingerprint(dst)==rows[i]['after'],'Unexpected installed panel')
    need(base.fingerprint(manifest.parent/str(i))==rows[i]['before'],'R13 backup changed')
    need(base.fingerprint(Path('/Library/Extensions/PhxAccel.kext'))==base.fingerprint(P/'PhxAccel.kext'),'Accelerator mismatch')
    subprocess.run([HERE/'ocvalidate',oc/'config.plist'],check=True)
    rows[i]['after']=base.fingerprint(K)
    new=tmp/'changes.plist'; new.write_bytes(plistlib.dumps(rows))
    base.transaction([(dst,K),(manifest,new)],back/'panel-fix',False)
    print('Verified panel replacement and R14 rollback manifest')

if __name__=='__main__':
    if sys.argv[1]=='build': build()
    elif sys.argv[1]=='check': check()
    elif sys.argv[1]=='install':
        sys.path.insert(0,str(P))
        import base
        base.HERE=HERE; base.BACK=Path('/var/root/Xingyao-R14'); base.apply=apply
        base.main('panel-fix')
    else: raise SystemExit(2)
