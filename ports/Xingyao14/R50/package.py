from pathlib import Path as P
import hashlib,shutil,subprocess as sp,re
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R50';old=root/'R49';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (d/'install.log').exists()
a=(src.parent/'R49/install.sh').read_text().replace('Xingyao-R49','Xingyao-R50').replace('.wake49','.wake50').replace('9ff19d24c1586a8ecc0ed2d5c9dd40ad207901c502a9e7e0acf427e669816a5c',sha(old/'xywake')).replace('! -e $G/xy47-domain-off','-f $G/xy47-domain-off').replace('== 127','== 3').replace('phx_pm_vcn_s0i3) == 1','phx_pm_vcn_s0i3) == 0')
a=a[:a.index('install -m644 /dev/null')]+a[a.index('rollback(){'):];(d/'install.sh').write_text(a)
seal=d/'SHA256SUMS';seal.write_text(''.join(sha(d/n)+'  '+n+'\n' for n in ['xywake','install.sh']))
a=(old/'Local.command').read_text().replace(sha(old/'SHA256SUMS'),sha(seal)).replace(sha(old/'xywake'),sha(d/'xywake')).replace('R49','R50').replace('保留内屏链路并补充 OLED 唤醒重试','修复长睡后输入监听和面板重试过早结束');(d/'Local.command').write_text(a);(d/'Local.command').chmod(0o700)
for n in ['resume.sh','tmp/unlock']:shutil.copy2(old/n,d/n)
(d/'tmp/install.plist').write_text((old/'tmp/install.plist').read_text().replace('R49','R50').replace('r49install','r50install'))
for n in ['Local.command','install.sh','resume.sh']:sp.run(['bash','-n',d/n],check=True)
