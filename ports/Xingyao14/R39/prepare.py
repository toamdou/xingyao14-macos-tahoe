from pathlib import Path as P
import hashlib,plistlib,shutil,subprocess as sp,os
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R39';old=root/'R37'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old/'postboot.py')=='78dd65f83b98818816832e941ecf1b3f54dae0f98027dfe75a9348f5ec4b0aba'
assert sha(old/'audit.py')=='fc70ae1c60f95b9c032ea15ded4ee696d189753557af899eaddc712930a0be8d'
a=(old/'audit.py').read_text().replace(' if dst.name in (\'phxcppcd.sh\''," if dst.name in ('bringup5.sh','r18-power.sh','recover_vcn.sh'):src=here/dst.name\n if dst.name in ('phxcppcd.sh'").replace("here/'update.py'","here/'repair.py'").replace('R37 active','R39 active')
a+="\nsp.run(['/usr/bin/python3','-IB',here.parent/'R37/update.py','verify'],check=True)\n"
assert 'src=here/dst.name' in a
p=(old/'postboot.py').read_text().replace('r37audit','r39audit').replace('R37/','R39/')
for file,text in [('postboot.py',p),('audit.py',a)]:compile(text,file,'exec');(d/file).write_text(text)
seal=sha(d/'SHA256SUMS')
s=(old/'Local.command').read_text().replace('星耀 R37 · 备份 EFI 并更新 XY74Bringup 调频诊断与控制中心充电功率，保留 SSE。','星耀 R39 · 备份并修复三处显卡版本校验，恢复下次启动接管，使用安全睡眠档。保留 SSE。').replace('update.py','repair.py').replace('/usr/bin/sudo -k',f'[[ $seal == {seal} ]] || exit 1\n/usr/bin/sudo -k')
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
s=(old/'activate.sh').read_text().split('python3 -IB update.py verify')[0]+'''python3 -IB repair.py verify
python3 -IB postboot.py --prepare
echo 'R39 ready for natural boot'
'''
(d/'resume.sh').write_text(s)
for n in ['Local.command','resume.sh']:sp.run(['bash','-n',d/n],check=True)
shutil.copy(old/'tmp/unlock',d/'tmp/unlock')
v=plistlib.loads((old/'tmp/once.plist').read_bytes());v.update(Label='local.xingyao.r39once',WorkingDirectory=str(d),ProgramArguments=[str(d/'tmp/unlock')],StandardOutPath=str(d/'tmp/unlock.log'),StandardErrorPath=str(d/'tmp/unlock.err'))
(d/'tmp/once.plist').write_bytes(plistlib.dumps(v))
