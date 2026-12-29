"""Read only on the OS. Run from 780mmetal. Output belongs outside Git."""
from pathlib import Path as P
import os,sys,subprocess as sp,re,plistlib,hashlib,datetime,tempfile,tarfile,io,json
os.umask(0o077)
root=P.cwd(); w=P('Wujie'); s=w/'scripts'; m=s/'macos'; u=s/'macmini'; b=m/'build-out'; e=m/'custom-efi'; g=P('/Users/Shared/gpu'); xy=P('Xingyao/ports/Xingyao14'); bk=P('私有备份')
assert (bk/'现役/config.plist').is_file() and (e/'config.sanitized.plist').is_file()
out=root/'资料/核查'/datetime.datetime.now().strftime('实机-%Y%m%d-%H%M%S');out.mkdir();os.environ['TMPDIR']=str(out)
def cmd(*a,optional=False):
 p=sp.run(a,capture_output=True,text=True,errors='replace');
 if p.returncode and not optional:raise RuntimeError((a,p.stderr[:250]))
 return p.stdout.strip()
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.read_bytes()).hexdigest()
def plist(x):return plistlib.loads(x.read_bytes())
def table(name,header,rows):
 rows=list(rows); header=header.split();assert all(len(r)==len(header) for r in rows)
 def line(r):return '| '+' | '.join(str(a).replace('|','∣').replace('\n',' ') for a in r)+' |\n'
 (out/(name+'.md')).write_text('# '+name+' · '+str(len(rows))+'\n\n'+line(header)+line(['---']*len(header))+''.join(map(line,rows)))
 print(name,len(rows))
def uuid(f):
 r=re.search(r'UUID: ([\dA-F-]+)',cmd('dwarfdump','--uuid',f,optional=True));return r[1] if r else '未知'
rev=cmd('git','-C',w,'rev-parse','HEAD'); assert rev.startswith('190221c')
x=plist(bk/'现役/config.plist'); y=plist(e/'config.sanitized.plist'); cfg=[x,y]
loaded={a:(v,k) for a,v,k in re.findall(r'\s([\w.-]+) \(([^)]+)\) ([A-F0-9-]{36})',cmd('kmutil','showloaded')) if not a.startswith('com.apple.')};assert 'org.luuumi.PhxAccel' in loaded or any(i.endswith('.PhxAccel') for i in loaded)
table('01-内核实载','BundleID 版本 UUID',[(i,*p) for i,p in loaded.items()])
alias=dict(zip('XY74BT XY74I2C XY74WiFi XY74Bringup XY74CPPC XY74XHCILagFix XY74Idle'.split(),'BTLEAdvFixup VoodooI2C ForbiddenItlwm PhxBringup PhxCPPC XHCILagFix PhxS0ix'.split()))
def key(i):return '/'.join(alias.get(j,j) for j in i['BundlePath'].replace('.kext','').replace('/Contents/PlugIns','').split('/'))
def group(k):
 for n,v in [('D','Panel SDC4203 Brightness'),('S','Idle S0ix CPPC'),('G','Bringup'),('W','BTLE Bluetooth BTPatch BlueTool itlwm Itlwm'),('U','USB XHCI Xhci UTB HoRNDIS'),('I','PS2 I2C GPIO Input PowerButton'),('A','HDA ALC'),('F','TouchID')]:
  if any(t in k for t in v.split()):return n
 return 'B'
with tarfile.open(bk/'指纹前EFI.tar.gz') as z: raw=z.extractfile('EFI.tar').read()
with tarfile.open(fileobj=io.BytesIO(raw)) as t,tarfile.open(bk/'现役/NativeTouchID.kext.tar') as nt:
 a,d=[{key(i):(n,i) for n,i in enumerate(c['Kernel']['Add'],1)} for c in cfg]; rows=[];seen=set();hashes=[]
 for k in dict.fromkeys([*a,*d]):
  state=[];obs='—';match='—'; target=None
  for col in (a,d):
   if k not in col:state.append('—');continue
   n,i=col[k];state.append(f"{n} {'开' if i['Enabled'] else '关'} {i['BundlePath'].replace('/Contents/PlugIns','')}")
  if k in a:
   i=a[k][1];prefix=i['BundlePath']+'/';reader=nt if k=='NativeTouchID' else t
   if reader==t:prefix='EFI/OC/Kexts/'+prefix
   def get(p):return reader.extractfile(prefix+p).read()
   try:
    info=plistlib.loads(get(i['PlistPath'].strip()));bid=info['CFBundleIdentifier'];exe=i['ExecutablePath'].strip();v=info.get('CFBundleVersion','?')
    obs=bid+' '+str(v)+' / '
    if not i['Enabled']:obs+='禁用项'
    elif not exe:obs+='仅 plist'
    elif bid in loaded:obs+=loaded[bid][1][:8];seen.add(bid)
    else:obs+='未见独立加载'
    data=get(exe) if exe else get(i['PlistPath'].strip());h=sha(data)
    if exe and i['Enabled']:
     with tempfile.NamedTemporaryFile(dir=out) as tmp:
      tmp.write(data);tmp.flush();uid=uuid(tmp.name)
     if bid in loaded and uid!=loaded[bid][1]: obs+=' UUID不符'
    targets=list(b.glob('*/'+k+'.kext'))+[e/'Kexts'/(k+'.kext')]
    for f in targets:
     if (f/'Contents/Info.plist').is_file():
      src=plist(f/'Contents/Info.plist');target=f/'Contents/MacOS'/src['CFBundleExecutable'] if 'CFBundleExecutable' in src else f/'Contents/Info.plist';break
    match=('相同' if h==sha(target) else '不同') if target else '无配对载荷'
    hashes.append([k,h,sha(target) if target else '—'])
   except KeyError as err:obs='归档未见 '+str(err)
  rows.append([group(k),*state,obs,match])
 table('02-注入对照','任务 星耀序号及路径 无界序号及路径 归档身份及实载UUID 可执行文件比较',rows)
 table('03-EFI载荷','组件 星耀SHA256 无界SHA256',hashes)
 print('other loaded',set(loaded)-seen)
 rows=[]
 for section,sub in [('ACPI','Add'),('UEFI','Drivers')]:
  left,right=[{i['Path']:('%d %s'%(n,'开' if i['Enabled'] else '关')) for n,i in enumerate(c[section][sub],1)} for c in cfg]
  for k in dict.fromkeys([*left,*right]):
   try:local=t.extractfile('EFI/OC/'+('ACPI' if section=='ACPI' else 'Drivers')+'/'+k).read()
   except KeyError:local=None
   other=e/'ACPI'/k
   rows.append([section,k,left.get(k,'—'),right.get(k,'—'),('同' if sha(local)==sha(other) else '异') if local and other.is_file() else '—'])
 table('04-ACPI和UEFI','类别 文件 星耀 无界 同名内容',rows)
del raw
rows=[]
for section in ['Kernel','ACPI','Booter']:
 def patchid(i):return tuple(sorted((k,repr(v.strip() if isinstance(v,str) else v)) for k,v in i.items() if k not in ['Enabled','Comment']))
 L,R=[c[section]['Patch'] for c in cfg];used=set()
 for n,l in enumerate(L,1):
  j=next((j for j,r in enumerate(R) if j not in used and patchid(r)==patchid(l)),None)
  if j is not None:used.add(j)
  rows.append([section,n,l['Enabled'],j+1 if j!=None else '—',R[j]['Enabled'] if j!=None else '—',l['Comment']])
 for j,r in enumerate(R):
  if j not in used:rows.append([section,'—','—',j+1,r['Enabled'],r['Comment']])
table('05-补丁逐项','组 星耀序号 开启 无界同内容序号 开启 说明',rows)
rows=[]
for sec,sub in [('Kernel','Quirks'),('Kernel','Emulate'),('ACPI','Quirks'),('UEFI','Quirks'),('Booter','Quirks'),('Misc','Boot'),('UEFI','Output'),('DeviceProperties','Add')]:
 l,r=[c[sec][sub] for c in cfg]
 for k in sorted(set(l)|set(r)):
  if l.get(k)!=r.get(k):rows.append([sec+'/'+sub,k,*[str({j:repr(v) if j=='layout-id' else '存在' for j,v in d[k].items()}) if sec=='DeviceProperties' and k in d else repr(d.get(k,'—')) for d in (l,r)]])
table('06-配置差值','节 键 星耀 无界',rows)
args=[c['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']['boot-args'].split() for c in cfg];live=cmd('sysctl','-n','kern.bootargs').split()
table('07-引导参数','项目 星耀归档 实际启动 无界模板',[[a,*['有' if a in v else '—' for v in [args[0],live,args[1]]]] for a in dict.fromkeys(sum(args,[]))])
rows=[]
for f in sorted([*P('/Library/LaunchDaemons').glob('local.*.plist'),*P('/Library/LaunchDaemons').glob('com.lzhoang*.plist'),*(P.home()/'Library/LaunchAgents').glob('local.xingyao*.plist')]):
 p=plist(f);label=p['Label'];domain='system' if 'LaunchDaemons' in str(f) else 'gui/'+str(os.getuid()); text=cmd('launchctl','print',domain+'/'+label,optional=True);v=re.search(r'^\s*state = (.+)',text,re.M);ref=next(m.rglob(f.name),None)
 rows.append([label,' '.join(p.get('ProgramArguments',[])[:3]),v[1] if v else '未查到',('相同' if plist(ref)==p else '不同') if ref else '未找到同名 plist'])
table('08-服务','标签 入口 launchctl 无界',rows)
rows=[];runtime=m/'runtime';other=m/'ext-display';links={}
for target,source in [(runtime,g),(other,g/'hdmi'),(w/'hardware-profile/linux-firmware-wujie14',g/'fw')]:
 for f in target.rglob('*'):
  if not f.is_file() or f.suffix in ['.c','.plist'] or f.name in ['SHA256SUMS.txt','install.sh']:continue
  a=source/f.relative_to(target)
  if f.name=='nvmtl-allow.txt':a=P('/Library/GPUBundles')/f.name
  links[a]=f
links[g/'bringup5.sh']=u/'bringup5_wujie14.sh';links[g/'phxcppcd.sh']=m/'phxcppcd.sh'
for a in g.rglob('*'):
 if a.is_file() and not a.is_symlink() and a.relative_to(g).parts[0]!='ctl' and a.suffix not in ['.log','.txt'] and a.stat().st_size and a.name!='daemon-state':links.setdefault(a,None)
for a,f in sorted(links.items()):
 l=sha(a) if a.is_file() else None;r=sha(f) if f else None
 rows.append([str(a).replace(str(g)+'/',''),str(f or '—'),('同' if l==r else '异') if l and r else '仅星耀' if l else '仅上游映射路径',l or '—',r or '—'])
table('09-运行时文件','星耀相对gpu或绝对路径 上游路径 比较 星耀SHA256 无界SHA256',rows)
rows=[]
for path in ['/Library/Extensions/PhxAccel.kext','/Library/GPUBundles/*.bundle','/Library/Video/Plug-Ins/Phx*.bundle','/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU/VideoPlugIns/*.bundle','/Library/Audio/Plug-Ins/HAL/XingyaoAudio.driver']:
 for a in sorted(P('/').glob(path[1:])):
  f=next((a/'Contents/MacOS').iterdir());otherfile=next(b.glob('*/'+a.name+'/Contents/MacOS/'+f.name),None);rows.append([str(a),str(a.resolve()) if a.is_symlink() else '实体',uuid(f),sha(f),uuid(otherfile) if otherfile else '—',sha(otherfile) if otherfile else '—'])
table('10-用户态及AuxKC源文件','入口 链接目标 星耀UUID 星耀SHA256 无界UUID 无界SHA256',rows)
rows=[]; names=set(cmd('sysctl','-aN').splitlines());livekeys={i[6:] for i in names if re.match(r'^debug\.(phx|nvaccel|xingyao)',i)};assert len(livekeys)>200
macros={}
for src in [*u.glob('*.cpp'),*u.glob('phxs0ix/*.cpp'),*u.glob('phxcppc/*.cpp')]:
 text=src.read_text();
 for mm in re.finditer(r'SYSCTL_\w+\(\s*_debug\s*,\s*[^,]+,\s*((?:phx|nvaccel|xingyao)\w+)',text):macros[mm[1]]=src.name+':'+str(text.count('\n',0,mm.start())+1)
 for mm in re.finditer(r'(?:NVACCEL_CNT|PHX_PM_RO|S0IX_RO)\(\s*((?:nvaccel_|phx)\w+)',text):macros[mm[1]]=src.name+':'+str(text.count('\n',0,mm.start())+1)
for k in sorted(livekeys|macros.keys()):rows.append([k,'有' if k in livekeys else '未枚举',macros.get(k,'未直接匹配宏')])
table('11-内核接口','debug键 星耀 上游声明',rows)
values={};keys='''phx_pm_mode phx_pm_race_idle_cap phx_pm_up phx_pm_race_burst_subs phx_pm_race_fast_ms phx_pm_gfxoff_delay_ms phx_pm_cg phx_pm_gfxoff phx_pm_gfx_max phx_pm_throttler phx_pm_dcn_s0i3 phx_pm_vcn_s0i3 phx_deep_idle_resume phx_wake_flags phx_wake_stage phx_wake_fence_ok phx_wake_cmos phx_vm_diag phx_irq_stat phx_irq_fence phx_irq_fallback_us phx_gcfault_stat phx_hang_kills phxvcn_stat phxmmvm_stat phx_av1_cap phx_hevc_boardid phxfb_zerocopy phxfb_zc_faults phxfb_zc_flips phxfb_vbl_n phxfb_vbl_late_us_max phxfb_deflash_ok phxfb_deflash_tmo phxfb_wake_deflash phxfb_async_flip nvaccel_iop_async nvaccel_iop_async_drop nvaccel_iop_async_refused nvaccel_iop_ok_h0 nvaccel_iop_fail nvaccel_iop_vsync nvaccel_iop_sse nvaccel_surface_gpu_on nvaccel_surface_gpu_timeouts nvaccel_heads_published phxagdc_refused phxs0ix_sleeps phxs0ix_s0i3_total_us phxs0ix_blockers phxs0ix_rsmu_auto phxs0ix_gpe_mask phxs0ix_gpe_only phxs0ix_gpe_clear phxs0ix_gpio_wake phxs0ix_gpio_pin phxs0ix_ec_mods phxs0ix_ec_drain phxs0ix_trace_cmos phxs0ix_lps0 phxs0ix_pc6_en phxs0ix_aspm_l12 phxs0ix_acpi_ps3 phxs0ix_hpetfix phxs0ix_d3hot phxs0ix_cstate phxs0ix_idle_cstate phxs0ix_no_rtc_wake phxs0ix_oshint phxs0ix_clpc phxs0ix_clpc_ac phxs0ix_clpc_stat phxs0ix_choose_cpu phxs0ix_clpc_idle_epp_ac phxs0ix_clpc_idle_epp_dc phxs0ix_idle_stat phxs0ix_stat phx_tlb_defer phx_vm_frag phxfb_gamma_stat phxfb_drr_stat phxfb_deflash_autoresume'''.split()
for k in keys:
 if k in livekeys:values[k]=cmd('sysctl','-n','debug.'+k,optional=True).split('\n')[0][:400]
for a in sorted((g/'ctl').iterdir()):
 if a.name in 'awdl cppc-boost cppc-mode gfxoff gpu-cap idle-cstate irq-fence surf-sync vcn xy101-profile xy101-wifi zerocopy drr drr-hz'.split():values['ctl/'+a.name]=a.read_text().strip()[:50]
values.update(power=cmd('pmset','-g','batt').splitlines()[0],build=cmd('sw_vers','-buildVersion'),time=datetime.datetime.now().astimezone().isoformat(),upstream=rev)
table('12-现场读数','键 值',values.items());(out/'snapshot.json').write_text(json.dumps(values,indent=2,ensure_ascii=False))
rows=[]
for file in ['PhxS0ix.cpp','phx_clpc_policy.h','Info.plist','test_phxclpc_policy_unit.c']:
 f=u/'phxs0ix'/file;local=xy/'R14/S0ix'/file;base=sp.check_output(['git','-C',w,'show','d20ee21:'+str(f.relative_to(w))]).decode();tmp=out/'base';tmp.write_text(base)
 p=sp.run(['git','merge-file','-p',local,tmp,f],capture_output=True);tmp.unlink();assert 0<=p.returncode<128
 rows.append([file,cmd('git','diff','--no-index','--numstat',local,f,optional=True).split('\t')[0:2],p.returncode,sha(local),sha(f)])
table('13-三方合并','S0ix文件 星耀到无界增删 冲突块 星耀SHA256 无界SHA256',rows)
for ref in ['d20ee21','8c8753e']:
 (out/(ref+'-190221c.tsv')).write_text(cmd('git','-C',w,'diff','--numstat',ref,rev)+'\n')
bridge=(xy/'R10.1/Drivers/Panel/XingyaoPanelBridge.cpp').read_text()
symbols=sorted(set(re.findall(r'"(__ZN8PhxAMDFB\w+)"',bridge)))
def entries(f):
 data=f.read_bytes();nm=cmd('nm','-an',f);o=cmd('otool','-l',f);section=re.search(r'sectname __text\s+segname __TEXT\s+addr (0x\w+)\s+size (0x\w+)\s+offset (\d+)',o);assert section
 result={}
 for sym in symbols:
  a=re.search(r'^([0-9a-fA-F]+) \w '+sym+r'$',nm,re.M)
  if a:
   addr=int(a[1],16);pos=int(section[3])+addr-int(section[1],16);result[sym]=(hex(addr),data[pos:pos+29].hex())
 return result
left,right=map(entries,[P('/Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel'),b/'ext-display/PhxAccel.kext/Contents/MacOS/PhxAccel'])
table('14-面板桥挂接','目标 星耀地址 星耀入口29B 无界地址 无界入口29B',[(k,*left.get(k,('—','—')),*right.get(k,('—','—'))) for k in symbols])
rows=[]
for f in ['bringup5.sh','phxboot.sh','phxcppcd.sh','hdmi/hdmid.sh','vcnup/recover_vcn.sh','xy-spin.sh','xywake','xy-display.sh','xy-gating.sh','xy-media.sh','xy-devices.sh','zcperm.sh','full.sh','vcnup/vcn_up.sh','vcnup/vcnboot.sh','vcnup/vcnwake.sh']:
 a=g/f; rows.append([f,sha(a),', '.join(str(v.relative_to(xy)) for v in xy.rglob(a.name) if v.is_file() and sha(v)==sha(a)) or '未找到相同文件，取星耀现役副本'])
table('15-星耀源码追溯','现役文件 SHA256 星耀检出匹配',rows)
old=sp.check_output(['git','-C',w,'show','d20ee21:scripts/macmini/PhxNativeABI_wujie14.h']);assert sha(old)==sha(u/'PhxNativeABI_wujie14.h')
assert len(symbols)>=14
for k in ['01','02','03','04','05','06','07','08','09','10','11','12','13','14','15']:assert len(list(out.glob(k+'-*.md')))==1
(out/'README.md').write_text('# '+out.name+'\n\n'+''.join('* ['+f.stem+']('+f.name+')\n' for f in sorted(out.glob('*.md')))+'\n报告只在本机保存。只读枚举和白名单采样不是连续监控。\n')
print(out)
