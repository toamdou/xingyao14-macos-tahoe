from pathlib import Path as P
import hashlib,json,os,sys,shutil,subprocess as sp
os.umask(0o077);d=P.cwd();prev=d.parent/'R44';sys.path.insert(0,str(d));import install46 as m
assert d.name=='R46' and not (d/'.result').exists() and not (d/'local.log').exists()
(d/'digests.json').write_text(json.dumps([m.digest(m.old),m.digest(m.new)]))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(d/f)+'  '+f+'\n' for f in ['install46.py','digests.json']))
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(seal)).replace('install44.py','install46.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R46 · 仅备份和更新控制中心，修正 DRR 启动期间误报。保留图形保护和 SSE。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
s=(prev/'resume.sh').read_text();s=s[:s.index('python3 -IB postboot')]+s[s.index('launchctl kickstart'):];(d/'resume.sh').write_text(s.replace('install44.py','install46.py').replace('[],[],150','[],[],360'))
for f in ['Local.command','resume.sh']:sp.run(['bash','-n',f],check=True)
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R44',b'R46').replace(b'r44once',b'r46once'))
