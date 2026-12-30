def apply(oc,gpu,back,action,tmp):
 cfg=oc/'config.plist';aml=oc/'ACPI/SSDT-XY51.aml';saved=B/'changes';undo=action=='undo-r51';k=oc/'Kexts'
 orig=saved/str(len(files)+3) if undo else cfg
 if not undo:r.verify_config(cfg)
 data=plistlib.loads(orig.read_bytes());add=data['ACPI']['Add']
 need(not any(e['Path'].lower()==aml.name.lower() for e in add),'duplicate AML')
 add.append(dict(Enabled=True,Comment='HPT EC0 native Modern Standby methods',Path=aml.name))
 target=tmp/'config.plist';target.write_bytes(plistlib.dumps(data,sort_keys=False));target.chmod(0o600)
 need(plistlib.loads(target.read_bytes())==data,'config round trip')
 for n in ['XY74Idle','OpenUSB4','XY74Bringup','XY74Panel']:need(any(e['BundlePath']==n+'.kext' and e['Enabled'] for e in data['Kernel']['Add']),n)
 paths=files+[(k/'XY74Idle.kext',newIdle),(k/'OpenUSB4.kext',newUsb),(aml,D/aml.name),(cfg,target)]
 def verify(active):
  runtime(active)
  need(fp(k/'XY74Bringup.kext')==fp(bring) and fp(k/'XY74Panel.kext')==fp(panel),'GPU pair')
  for dst,src in paths[len(files):len(files)+2]:
   need(fp(dst)==fp(src if active else oldIdle if dst.name=='XY74Idle.kext' else oldUsb),dst);r.u.signed(dst)
  if active:need(fp(cfg)==fp(target) and fp(aml)==fp(D/aml.name),'AML + config')
  else:r.verify_config(cfg);need(not os.path.lexists(aml),'existing AML')
  sp.run([root/'R28/ocvalidate',cfg],check=True,stdout=sp.DEVNULL)
 verify(undo)
 if undo:
  r.transaction(paths,saved,True);verify(False)
  if once.exists():once.unlink()
  return
 sp.run([root/'R28/ocvalidate',target],check=True,stdout=sp.DEVNULL)
 need(not os.path.lexists(G/'xy51-domain-off') and not os.path.lexists(once) and not os.path.lexists('/var/db/xy51-display.pending'),'pending')
 if B.exists():
  need(not B.is_symlink() and set(p.name for p in B.iterdir())=={'screen','EFI.tar'},'unexpected backup contents')
  B.rename(B.with_name('Xingyao-R51-readonly'))
 B.mkdir(mode=0o700);archive=B/'EFI.tar';sp.run(['tar','-cf',archive,'-C',oc.parent.parent,'EFI'],check=True)
 for p in [cfg,*[f for folder in [k/'XY74Idle.kext',k/'OpenUSB4.kext'] for f in folder.rglob('*') if f.is_file()]]:need(sp.check_output(['tar','-xOf',archive,p.relative_to(oc.parent.parent)])==p.read_bytes(),p)
 regs=[0x500c,0x5001,0x55cc,0x3ae1,0x3ae2,0x3ae5,0x3ae6,0x3ac7,0x3ac9,0x3aca,0x3acb,0x3a8c,0x63d4,0x36a3,0x367d,0x367e,0x3694,0x5410,0x541a,0x541b,0x53d6,0x55d3]
 out=r.read(G/'phxctl/phxctl','regs',*map(hex,regs));(B/'screen').write_text(out)
 live={int(a,16):int(v,16) for a,v in re.findall(r'(0x\w+): (0x\w+)',out)}
 need(len(live)==len(regs) and 'error' not in out.lower() and all(live[a]==v for a,v in [(0x5001,0x11201),(0x55cc,0x10201),(0x3ae1,0),(0x3ae2,0),(0x3ae5,0),(0x3ae6,128),(0x3ac7,2879),(0x3ac9,0),(0x3aca,0),(0x3acb,128),(0x3a8c,0),(0x63d4,0x30011)]),('live scanout',live))
 verify(False);health();r.transaction(paths,saved,False)
 try:
  verify(True)
  for i,p in enumerate(prior+[oldIdle,oldUsb]):need(fp(saved/str(i))==fp(p),'backup')
  need(not off.is_symlink() and off.stat().st_uid==0 and not off.stat().st_size,'changed VCN guard')
  with once.open('x') as f:f.write(r.read('sysctl','-n','kern.bootsessionuuid')+' '+r.read('stat','-f','%i-%m',off)+'\n')
  os.sync()
 except BaseException:
  if once.is_file():once.unlink()
  r.transaction(paths,saved,True);raise
 print('R51 EFI, AML, scanout, scripts, guards and backup verified')
