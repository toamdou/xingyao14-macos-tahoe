#!/usr/bin/python3 -IB
"""On-demand controls for the P916F services. No background polling."""
import os,sys,re,time,subprocess as sp,tempfile,stat
from pathlib import Path as P
G=P('/Users/Shared/gpu'); C=G/'ctl'; H=G/'hdmi'; S=G/'.run/hdmi-state'
os.environ.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C')
def need(ok,msg):
 if not ok:raise SystemExit(msg)
def read(*args):return sp.check_output(args,text=True,stderr=sp.DEVNULL).strip()
def safe(p,folder=False):
 st=p.lstat();need((stat.S_ISDIR if folder else stat.S_ISREG)(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,str(p))
def put(p,v):
 safe(p.parent,True)
 if p.exists():safe(p)
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
  f.write((v+'\n').encode());os.fchmod(f.fileno(),0o644)
 os.replace(f.name,p)
def val(k):return read('/usr/sbin/sysctl','-n','debug.'+k)
def status():
 for key in ('phxfb_drr_stat','phxfb_gamma_stat','phx_hang_kills','phxfb_zc_faults','phxs0ix_sleeps','phxs0ix_s0i3_last_us','phxs0ix_blockers','xy24_usb','xy24_entered','xy24_exited','phxs0ix_pcie_aspm','phxvcn_stat','phxmmvm','phx_av1_cap','phx_hevc_boardid'):
  try:print(key,val(key))
  except sp.CalledProcessError:print(key,'unavailable')
def main(args):
 if args==['status']:return status()
 if args==['video']:
  a=val('phxvcn_stat');time.sleep(1);b=val('phxvcn_stat');count=lambda s:int(re.search(r'submits (\d+)',s)[1]);print(b);print('submits/s',count(b)-count(a));return
 if not args or args[0] not in ('repair','display','refresh','sleep','aspm','vcn'):raise SystemExit('status | video | repair all|vcn|wifi | display hdmi|dp|dp2 brightness|volume 0..100 | refresh auto|48..120 | sleep deep|shallow | aspm on|off | vcn full|decode|off')
 need(os.geteuid()==0,'需要本机管理员授权');safe(G,True);safe(C,True)
 need('xyphx=74' in read('sysctl','-n','kern.bootargs').split() and not any(x.exists() for x in (G/'phxboot-off',P('/var/db/phxboot.pending'),P('/var/db/vcnboot.pending'))) and val('phx_hang_kills')=='0' and val('phx_pm_state')=='1','启动或故障保护中')
 if args[0]=='display':
  need(len(args)==4 and args[1] in ('hdmi','dp','dp2') and args[2] in ('brightness','volume') and args[3].isascii() and args[3].isdigit() and 0<=int(args[3])<=100,'端口或百分比无效')
  port,key,percent=args[1:];suffix='' if port=='hdmi' else '-'+port
  for d in (H,G/'.run',S):safe(d,True)
  safe(H/('xy-'+port+'-verified'));p=S/('state'+suffix);safe(p)
  idx=0 if key=='brightness' else 2
  def state():
   values=list(map(int,p.read_text().split()));need(len(values)==4 and values[idx+1]>0,'显示器不支持此功能');return values[idx:idx+2]
  state();dest=S/(key+suffix);put(dest,percent)
  for _ in range(40):
   time.sleep(.2);current,cap=state()
   if not dest.exists() and current==(int(percent)*cap+50)//100:print('控制服务已确认',current,cap);return
  if dest.exists() and dest.read_text().strip()==percent:dest.unlink()
  raise SystemExit('显示器控制未确认')
 need(len(args)==2,'缺少参数');key,v=args
 if key=='repair':
  need(v in ('all','wifi','vcn'),'未知修复');stamp=int(time.time());p=C/'repair-status';before=p.stat().st_mtime_ns if p.exists() else 0
  put(C/'repair',f'repair-{v} {stamp}')
  for _ in range(45):
   time.sleep(.4)
   if p.exists() and p.stat().st_mtime_ns>before and 'repair-'+v+' ' in p.read_text():print(p.read_text().strip());return
  raise SystemExit('服务尚未确认')
 if key=='refresh':
  need(v=='auto' or (v.isascii() and v.isdigit() and 48<=int(v)<=120),'刷新率无效');put(C/'drr-hz','0' if v=='auto' else str(int(v)));put(C/'drr','1');return
 if key=='vcn':need(v in ('full','decode','off'),'无效视频档位');put(C/'vcn',v);return
 if key=='sleep':need(v in ('deep','shallow'),'无效睡眠档位');put(C/'sleep-mode',v);return
 if key=='aspm':need(v in ('on','off') and val('xy32_ax210') in ('0','1'),'需要专机 AX210 驱动');put(C/'ax210-aspm',v)
if __name__=='__main__':main(sys.argv[1:])
