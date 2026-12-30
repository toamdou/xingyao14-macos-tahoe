from pathlib import Path as P
import hashlib,os,shutil,subprocess as sp,plistlib
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R41';prev=root/'R40';os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(prev/'SHA256SUMS')=='be4929a4f1e957491d67f7167f1622bd00dca0132f63f4591ae3a0b28c5317d5'
sp.run(['shasum','-a256','-c','SHA256SUMS'],cwd=prev,check=True,stdout=sp.DEVNULL)
uid='0A41F0E1-1028-3F7A-8EEB-B9B83A1CE78C';old='6112220E-557B-3727-AB8F-9A140B8F3BCE'
power=(prev/'r18-power.sh').read_text().replace(old,uid).replace('reset_power(){','reset_power(){ setval xy41_pad 0 || :;').replace('policy(){','''pad_ready(){
 [[ ! -e "$G/xy41-pad-off" ]] || return 1
 local nub
 nub=$(ioreg -r -c VoodooI2CDeviceNub -d1 -l -w0) || return 1
 [[ $(grep -c 'class VoodooI2CDeviceNub' <<<"$nub") == 1 ]] &&
 grep -q 'TPDD  <class VoodooI2CDeviceNub' <<<"$nub" &&
 grep -q '"IOName" = "BLTP7853"$' <<<"$nub" && grep -q '"Interrupt Mode" = "GPIO"$' <<<"$nub" &&
 grep -q '"gpioPin" = 8$' <<<"$nub" && grep -q '"gpioIRQ" = 8$' <<<"$nub" && grep -q '"i2cAddress" = 44$' <<<"$nub"
}
policy(){''').replace('  lastmode=$mode:$sleepmode','''  if [[ $hint == 1 ]] && pad_ready;then setval xy41_pad 1;else setval xy41_pad 0;fi
  lastmode=$mode:$sleepmode''').replace('  sysctl debug.xy32_pep_stage','  sysctl debug.xy41_pad debug.xy41_time debug.phxs0ix_ioapic_wake debug.phxs0ix_gpio_diag debug.phxs0ix_pmc_idlemask_q debug.phxs0ix_pmc_idlemask_act debug.phxs0ix_pmc_oshint_err debug.phxs0ix_pci_d0 debug.xy32_pep_stage')
(d/'r18-power.sh').write_text(power);(d/'r18-power.sh').chmod(0o755)
sp.run(['bash','-c','G=/Users/Shared/gpu\n'+power[power.index('pad_ready(){'):power.index('policy(){')]+'pad_ready'],check=True)
s=(prev/'install40.py').read_text().replace('Xingyao-R40','Xingyao-R41').replace("('R40',None)","('R40','"+sha(prev/'SHA256SUMS')+"'),('R41',None)")
s=s[:s.index('old=')]+f"old='{old}';uid='{uid}'\n"+'''before=root/'R32/payload/PhxS0ix.kext';after=D/'idle/build/PhxS0ix.kext';binary='Contents/MacOS/PhxS0ix'
need(sha(before/binary)=='951255deb9a67948d8ec1cc9f33498ad8cc878ad71b1d0c4589ab24ff2d15d12','before')
need(sha(after/binary)=='3a9d7fb0895f6ffa9713d7f1b9e765ce1edaf82c154e2bb475c70619e35b1f77' and uid in r.read('dwarfdump','--uuid',after/binary),'candidate');r.u.signed(after)
files=[(G/'r18-power.sh',D/'r18-power.sh')]
def runtime(active):
 for n in ('bringup5.sh','vcnup/recover_vcn.sh'):need(fp(G/n)==fp(root/'R40'/P(n).name),n)
 for dst,src in files:
  base=root/'R40'/src.name
  need(src.read_text().count(uid)==1 and old not in src.read_text() and 'FACC3713-9AC0-3607-8547-51404B6F8D89' in src.read_text(),src)
'''+s[s.index('  need(not dst.is_symlink()'):]
s=s.replace("root/'R39/repair.py'","root/'R40/install40.py'").replace('XY74Bringup.kext','XY74Idle.kext').replace('undo-r40','undo-r41').replace("root/'R39'/src.name","root/'R40'/src.name").replace('R40 EFI, ocvalidate, 3 UUID guards','R41 EFI, ocvalidate, input wake guards').replace('R40 scripts','R41 scripts').replace('R40 preflight','R41 preflight').replace('  runtime(active);','  need(fp(oc/\'Kexts/XY74Bringup.kext\')==fp(root/\'R40/bringup/build/PhxBringup.kext\'),\'R40 GPU\')\n  runtime(active);')
(d/'install41.py').write_text(s)
with (d/'SHA256SUMS').open('w') as f:
 for p in [d/'install41.py',d/'r18-power.sh',*sorted((d/'idle/build/PhxS0ix.kext').rglob('*'))]:
  if p.is_file():print(sha(p),p.relative_to(d),sep='  ',file=f)
s=(prev/'Local.command').read_text().replace(sha(prev/'SHA256SUMS'),sha(d/'SHA256SUMS')).replace('install40.py','install41.py');s=s[:s.index("echo '星耀")]+"echo '星耀 R41 · 备份 EFI，更新睡眠驱动和输入唤醒保护，保留 R40 GPU，不重启。请在本机验证管理员身份。'\n"+s[s.index('seal='):]
(d/'Local.command').write_text(s);(d/'Local.command').chmod(0o700)
a=(prev/'audit.py').read_text().replace(" f,=(k/", " if k.name=='PhxS0ix.kext':k=here/'idle/build/PhxS0ix.kext'\n f,=(k/").replace("'recover_vcn.sh'):src=here/dst.name","'recover_vcn.sh'):src=(here if dst.name=='r18-power.sh' else here.parent/'R40')/dst.name").replace('install40.py','install41.py').replace('R40 active','R41 active')+"\nprint('Input wake',val('xy41_pad'),val('xy41_time'),val('phxs0ix_ioapic_wake'))\n"
(d/'audit.py').write_text(a);(d/'postboot.py').write_text((prev/'postboot.py').read_text().replace('R40/','R41/').replace('r40audit','r41audit'))
(d/'resume.sh').write_text((prev/'resume.sh').read_text().replace('install40.py','install41.py').replace('r39audit','r40audit').replace('R39/','R40/').replace('R40 ready','R41 ready'))
for n in ('resume.sh','Local.command','r18-power.sh'):sp.run(['bash','-n',d/n],check=True)
shutil.copy(prev/'tmp/unlock',d/'tmp/unlock');(d/'tmp/once.plist').write_bytes((prev/'tmp/once.plist').read_bytes().replace(b'R40',b'R41').replace(b'r40once',b'r41once'))
