import subprocess as sp,sys,re
from pathlib import Path as P
here=P(__file__).resolve().parent;pair=here.parent/'R33';root=pair.parent/'R32'
h=root.parent/'R28';sys.path.insert(0,str(h));import upgrade as u
from base import require,fingerprint
read=lambda *a:sp.check_output(a,text=True).strip()
val=lambda k:read('sysctl','-n','debug.'+k)
loaded=read('kmutil','showloaded').upper()
for k in u.r.P.glob('*.kext'):
 if k.name=='PhxBringup.kext':k=here.parent/'R40/bringup/build/PhxBringup.kext'
 if (root/'payload'/k.name).is_dir():k=root/'payload'/k.name
 if k.name=='PhxS0ix.kext':k=here.parent/'R43/idle/build/PhxS0ix.kext'
 if k.name=='XingyaoPowerButton.kext':k=here/'payload'/k.name
 f,=(k/'Contents/MacOS').glob('*');uid=read('dwarfdump','--uuid',f).split()[1];print(k.stem,uid,'loaded' if uid in loaded else 'not loaded');require(uid in loaded,k)
require('DC01E5A8-63C1-35D0-A58B-9CA0114A22F9' in loaded,'CPPC')
for dst,src in u.layout(P('offline'))[:-1]:
 if (root/'payload'/src.name).exists():src=root/'payload'/src.name
 if dst.name in ('bringup5.sh','r18-power.sh','recover_vcn.sh'):src=(here.parent/'R43' if dst.name=='r18-power.sh' else here.parent/'R40')/dst.name
 if dst.name in ('phxcppcd.sh','r20-policy.py'):src=here.parent/'R35'/dst.name
 if dst.name=='xywake':src=here/'xywake'
 if dst==u.app:src=here.parent/'R46'/u.app.name
 if dst.is_absolute():require(fingerprint(dst)==fingerprint(src),dst)
require('state = running' in read('launchctl','print','system/local.xingyao.xywake'),'xywake')
require(u.sha(u.GPU/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','phxboot')
require('CB7FCA4C-4370-33EE-A40D-A1DAAB8A3D50' in loaded,'OpenUSB4')
sp.run(['/usr/bin/python3','-IB',here.parent/'R42/firmware.py','live'],check=True)
import plistlib
nodes=plistlib.loads(sp.check_output(['ioreg','-arc','OpenUSB4','-d1']))
require(sorted(n.get('AMDControllerFunction',0) for n in nodes)==[5,6] and all(n.get('AMDState')=='host-router-enumerated' for n in nodes),'dual NHI')
require(re.search(r'"phx-build" = 85\b',read('ioreg','-rc','PhxBringup','-d1')),'B85')
for k,v in dict(phxs0ix_ready=1,phxs0ix_cbase=1043,phxs0ix_gpe_mask=2048,phxs0ix_gpio_wake=1,phxs0ix_rsmu_auto=0,phx_hang_kills=0,nvaccel_iop_fail=0,phxfb_zc_faults=0,phx_pm_state=1).items():require(val(k)==str(v),k)
require(u.sha(here/'verify46.py')=='d13c38c5f44eef325d7762357ee69574864a515051c45ed7d29d77416a4ad8d2','R46 runtime')
require(u.sha(here.parent/'R46/digests.json')=='e22bbae59a154b851d9a603fc2b3d6a4d54f9b421e15ac0bd104ae702267ce08','R46 digest')
sp.run(['/usr/bin/python3','-IB',here/'verify46.py'],check=True)
sp.run(['/usr/bin/python3','-IB',here.parent/'R46/install46.py','verify'],check=True)
require(val('phxfb_zerocopy')=='0' and not P('/var/run/xy101.trial').exists(),'SSE expected')
sp.run(['/usr/bin/python3','-IB',here.parent/'R45/install45.py','verify'],check=True)
require('state = running' in read('launchctl','print','system/local.phxcppcd'),'CPPC service')
require('state = running' in read('launchctl','print','system/local.xingyao.r18power'),'power service')
sleep=u.GPU/'ctl/sleep-mode'
shallow=sleep.exists() and sleep.read_text().strip()=='shallow'
require(val('phxs0ix_oshint')==str(int(not shallow)),'OS_HINT')
print('PEP',val('xy32_pep_stage'))
mode=(u.GPU/'ctl/r20-sleep').read_text().strip();mode="safe" if shallow else mode;require([int(val(k)) for k in ['phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3']]=={'board':[64,3,0],'media':[0,3,0],'safe':[0,0,0]}.get(mode),'sleep mask')
for k in 'phxs0ix_clpc_stat phxs0ix_ecore_cnt phxs0ix_ecore_max_perf phxs0ix_clpc_dc_max_fg phxs0ix_clpc_dc_max_norm phxfb_drr_idle_ms phxfb_drr_stat phxfb_gamma_stat phxfb_zerocopy phxfb_zc_flips phxvcn phxmmvm phxs0ix_sleeps phxs0ix_s0i3_last_us phxs0ix_blockers xy24_usb xy24_entered xy24_exited'.split():print(k,val(k).splitlines()[0])
import time
for _ in range(15):
 if 'ready=16 ' in val('phxs0ix_clpc_stat'):break
 time.sleep(2)
require('ready=16 ' in val('phxs0ix_clpc_stat'),'CPPC incomplete')
if 'AC Power' in read('pmset','-g','batt').splitlines()[0]:require(val('phxs0ix_ecore_cnt')=='0','AC core policy')
require(val('phxvcn_stat').startswith('vcn 1 stuck 0 ') and val('phxmmvm')=='1','media')
print('R44 active, inspect real monitor and sleep results separately')

for k in ('dpm_min','dpm_max','hardmin','softmax','race_boosts','race_drops','race_burst_busy','gfxoff_fast','errors'):print(k,val('phx_pm_'+k))

for key in ('reads','status','lo','hi'):print('DPM table',key,val('xy36_dpm_'+key))

status=read(u.GPU/'xywake','--status');print(status)
m=re.fullmatch(r'saved=(\d+) active=(\d+) lid=(-?\d+)',status);require(m and m[1]==m[2],'power actions')

print('Input wake',val('xy41_pad'),val('xy41_time'),val('phxs0ix_ioapic_wake'))
