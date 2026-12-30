from pathlib import Path as P
import sys,os,subprocess as sp,hashlib,plistlib,fcntl,re
D=P(__file__).resolve().parent;root=D.parent;G=P('/Users/Shared/gpu');B=P('/var/root/Xingyao-R44')
os.umask(0o077);os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(v,m):
 if not v:raise RuntimeError(str(m))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v,h in [('R32','05b2db48e6308adc2f1dcd83dbd46d4d65f9b7033b3796f242c56803a807dff2'),('R39','7b1edbc3a948f9a858a620fdcda0ccc48e3b0ef5e70a6bf7d653ebe86fc9fdc4'),('R40','be4929a4f1e957491d67f7167f1622bd00dca0132f63f4591ae3a0b28c5317d5'),('R41', '25c12ca156170459140890db427effd4db3ac6359790ed0345a4b53372208dab'),('R42', '22fd607c146120c7ef7b428c55690d03100d9abee62c28a4b2c9316a724bef60'),('R43', '5a454cde99bb889b0255693fc50c670e4476df94f32df22a97d6fd1654f9c6c4'),('R44',None)]:
 if h:need(sha(root/v/'SHA256SUMS')==h,v)
 sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=root/v,check=True,stdout=sp.DEVNULL)
sys.path.insert(0,str(root/'R32'));import install as r
b=r.u.base;fp=r.fp;old='B64B0246-B7C0-31F1-B99F-8AE4290358BA';uid='DDD7363C-C8DC-3058-9965-6E3E14FB7FC1'
before=root/'R28/payload/XingyaoPowerButton.kext';after=D/'payload/XingyaoPowerButton.kext';binary='Contents/MacOS/XingyaoPowerButton'
need(sha(before/binary)=='5d7a7508c8c6a0317fca96bae9de80431dfaf6dc212a5bd2b54ed8cb740f4521','before')
need(sha(after/binary)=='0df6e6dbc2110bd5b9a76d6259385a373ce4beb368e17aba9d4edd3db52c03dc' and uid in r.read('dwarfdump','--uuid',after/binary),'candidate');r.u.signed(after)
app=r.u.app;files=[(G/'xywake',D/'xywake'),(app,root/'R46'/app.name)];prior=[root/'R42/xywake',root/'R37'/app.name,before]
need(sha(D/'xywake')=='8b530e46f870a44783c75f2bbf33c270b76c7b0a701b3ef2382d226a795c4e96','service')
need(sha(D/app.name/'Contents/MacOS/XingyaoControlCenter')=='49de5e2e3001cbb3c7702291683d48b05f4134011e78582d0cca59931b06bcf1','app')
need(sha(prior[0])=='a7934e8aa4fdb719d0b5665fa147a8b5ccb39a4c274243f80c3ba4c51723ae56','prior wake')
import json
manifest=root/'R37/app-manifest.json'
need(sha(manifest)=='4faa46ee9ec4b3e243e855de6438c76981db5cc17e52529f229543e7ae3e82ad' and fp(prior[1])==json.loads(manifest.read_text()),'prior app')
def runtime(active):
 for i,(dst,src) in enumerate(files):
  need(not dst.is_symlink() and dst.stat().st_uid==0 and not dst.stat().st_mode&0o022 and os.access(dst,os.X_OK) and os.access(src,os.X_OK) and fp(dst)==fp(src if active else prior[i]),dst)
  r.u.signed(src);r.u.signed(dst)
 need(fp(G/'r18-power.sh')==fp(root/'R43/r18-power.sh'),'R43')
 need(r.sha(r.u.r.KC)=='158b2ccb35674c73b82641e6dd4aab1940bfe44741cbeb2ab8cc911121819477','AuxKC')
 need(sha(G/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','boot')
 mode=G/'ctl/r20-sleep'
 need(not mode.is_symlink() and mode.stat().st_uid==0 and mode.read_text().strip() in ('safe','board','media'),'sleep')

 for n in ('phx-native-windowserver','zcperm-disable','zerocopy-off'):need((G/n).is_file(),n)
 for n in ('phxboot-off','phx-native-off','/var/db/phxboot.pending','/var/db/vcnboot.pending'):need(not os.path.lexists(G/n),n)
runtime(True)
