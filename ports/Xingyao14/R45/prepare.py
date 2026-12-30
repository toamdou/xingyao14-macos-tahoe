import hashlib,os,shutil,subprocess as sp
from pathlib import Path as P
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R45';prev=root/'R44';os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(prev/'SHA256SUMS')=='9ec8276a077c1856320e97c7ae1217cee106abf891c54117a3dd3de77f36727f'
if (d/'.result').exists() or (d/'audio.log').exists():raise SystemExit('Already started, keep the sealed files')
shutil.copy(src/'install45.py',d)
with (d/'SHA256SUMS').open('w') as f:
 for p in [d/'install45.py',*sorted((d/'hal/build/XingyaoAudio.driver').rglob('*'))]:
  if p.is_file():print(sha(p),p.relative_to(d),sep='  ',file=f)
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(d/'SHA256SUMS')).replace('install44.py','install45.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R45 · 备份并更新音效驱动。保留 SSE，不重启，不中断音频。请在本机认证。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s.replace('tee local.log','tee audio.log'));(d/'Local.command').chmod(0o700)
