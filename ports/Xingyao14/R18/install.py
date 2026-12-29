import os,sys,subprocess as sp,time,plistlib
from pathlib import Path as P
h=P(__file__).resolve().parent;sys.path.insert(0,str(h));import r14 as r
import base as b
os.umask(0o022);back=P('/var/root/Xingyao-R18');r.BACK=b.BACK=back;b.HERE=h;g=b.GPU
power=P('/Library/LaunchDaemons/local.xingyao.r18power.plist');zc='system/local.xingyao.zcperm';job='system/local.xingyao.r18power'
def run(*args):sp.run(args,check=True)
def val(k):return sp.check_output(['sysctl','-n','debug.'+k],text=True).strip()
def stop():
 sp.run(['launchctl','bootout',job]);sp.run(['launchctl','kill','SIGTERM',zc]);time.sleep(2)
 for key in ['phxfb_zerocopy','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3','phxs0ix_d3hot']:run('sysctl','-w','debug.'+key+'=0')
def apply(oc,gpu,backup,action,tmp):
 panel=oc/'Kexts/XY74Panel.kext';cfg=oc/'config.plist';save=back/'changes';flag=g/'zcperm-disable'
 paths=[(g/'xy-gamma',h/'xy-gamma'),(g/'r18-power.sh',h/'power.sh'),(power,h/'power.plist'),(g/'zcperm.sh',h/'zcperm.sh'),(r.ACC,r.P/'PhxAccel.kext'),(panel,r.P/panel.name),(r.KC,back/'candidate.kc')]
 b.require(b.sha(cfg)=='c1a96672ca37c6836a797636e65abd3be1b600842e9ca726c21eb44a2ead99bb','config')
 if action=='undo-core':
  stop();flag.touch();b.transaction(paths,save,True);return
 b.require(not back.exists() and flag.is_file() and not power.exists() and not (g/'xy-gamma').exists() and not (g/'r18-power.sh').exists(),'unexpected prior install')
 b.require(val('phx_hang_kills')=='0' and val('nvaccel_iop_fail')=='0' and val('phxfb_zerocopy')=='0' and not P('/var/run/xy101.trial').exists(),'health')
 b.require(b.sha(r.KC)=='1ced813d2974b99cf44972d54a5cae94d0edb87b975807f7ed563a7953be3e88','kc')
 for d in [panel,r.ACC]:b.require(b.fingerprint(d)==b.fingerprint(h.parent/'R16/payload'/d.name),d)
 for f in [h/'xy-gamma',r.P/panel.name,r.P/r.ACC.name]:run('codesign','--verify','--strict',f)
 run(h/'ocvalidate',cfg);back.mkdir(mode=0o700)
 run('tar','-cf',back/'EFI.tar','-C',oc.parent.parent,'EFI');b.require(sp.check_output(['tar','-xOf',back/'EFI.tar','EFI/OC/config.plist'])==cfg.read_bytes(),'backup')
 b.copy(r.KC,back/'original.kc');b.copy(r.ACC,back/'original.kext');b.copy(g/'zcperm.sh',back/'zcperm.sh');b.copy(flag,back/'zcperm-disable')
 r.stage(back/'candidate.kc');b.require(b.sha(r.KC)==b.sha(back/'original.kc'),'kc changed');b.transaction(paths,save,False)
 try:
  for d,s in paths:b.require(b.fingerprint(d)==b.fingerprint(s),d)
  b.require(r.inspect(r.KC)==r.inspect(back/'original.kc'),'kc inventory');run(h/'ocvalidate',cfg)
  for f in [panel,r.ACC]:run('codesign','--verify','--strict',f)
  print('R18 disk verified',b.sha(r.KC))
  run('launchctl','bootstrap','system',power)
  time.sleep(2)
  b.require([val(k) for k in ['phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3']]==['64','3','1'],'power')
  run('/bin/bash',h/'zcperm-ctl.sh','enable')
  time.sleep(3);b.require(val('phxfb_zerocopy')=='1' and val('phxfb_zc_faults')=='0','zc')
 except BaseException:
  flag.touch();stop();b.transaction(paths,save,True);raise
 print('R18 verified',val('phxfb_drr_stat'),val('phxfb_zc_flips'))
b.apply=apply;b.main({'install':'core','undo':'undo-core'}[sys.argv[1]])
