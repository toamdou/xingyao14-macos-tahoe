import subprocess as sp,sys,re
from pathlib import Path as P
h=P(__file__).resolve().parent;sys.path.insert(0,str(h));import upgrade as u
from base import require,fingerprint
read=lambda *a:sp.check_output(a,text=True).strip()
val=lambda k:read('sysctl','-n','debug.'+k)
loaded=read('kmutil','showloaded').upper()
for k in u.r.P.glob('*.kext'):
 f,=(k/'Contents/MacOS').glob('*');uid=read('dwarfdump','--uuid',f).split()[1];print(k.stem,uid,'loaded' if uid in loaded else 'not loaded');require(uid in loaded,k)
require('DC01E5A8-63C1-35D0-A58B-9CA0114A22F9' in loaded,'CPPC')
for dst,src in u.layout(P('offline'))[:-1]:
 if dst.is_absolute():require(fingerprint(dst)==fingerprint(src),dst)
require('state = running' in read('launchctl','print','system/local.xingyao.xywake'),'xywake')
require(u.sha(u.GPU/'phxboot.sh')=='84fac9ae4466e18cd9f23031fbff1fe1d3ffed5c8aa46caf2fc4b4d3fb156a1c','phxboot')
require(read(h/'tmp/topology')==(h/'topology.txt').read_text().strip(),'selector 30')
require(re.search(r'"phx-build" = 85\b',read('ioreg','-rc','PhxBringup','-d1')),'B85')
for k,v in dict(phxs0ix_ready=1,phxs0ix_cbase=1043,phxs0ix_gpe_mask=2048,phxs0ix_gpio_wake=1,phxs0ix_rsmu_auto=0,phx_hang_kills=0,nvaccel_iop_fail=0,phxfb_zc_faults=0,phx_pm_state=1).items():require(val(k)==str(v),k)
require('state = running' in read('launchctl','print','system/local.xingyao.r18power'),'power service')
mode=(u.GPU/'ctl/r20-sleep').read_text().strip();require([int(val(k)) for k in ['phxs0ix_d3hot','phx_pm_dcn_s0i3','phx_pm_vcn_s0i3']]=={'board':[64,3,0],'media':[0,3,0],'safe':[0,0,0]}.get(mode),'sleep mask')
for k in 'phxs0ix_clpc_stat phxs0ix_ecore_cnt phxs0ix_ecore_max_perf phxs0ix_clpc_dc_max_fg phxs0ix_clpc_dc_max_norm phxfb_drr_idle_ms phxfb_drr_stat phxfb_gamma_stat phxfb_zerocopy phxfb_zc_flips phxvcn phxmmvm phxs0ix_sleeps phxs0ix_s0i3_last_us phxs0ix_blockers xy24_usb xy24_entered xy24_exited'.split():print(k,val(k).splitlines()[0])
require('ready=16 ' in val('phxs0ix_clpc_stat'),'CPPC incomplete')
if 'AC Power' in read('pmset','-g','batt').splitlines()[0]:require(val('phxs0ix_ecore_cnt')=='0','AC core policy')
require(val('phxvcn_stat').startswith('vcn 1 stuck 0 ') and val('phxmmvm')=='1','media')
print('R28 active, inspect real monitor and sleep results separately')
