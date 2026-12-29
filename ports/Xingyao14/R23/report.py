from pathlib import Path as P
import re,sys,datetime as dt
root=P(__file__).resolve().parent
def parse(text):
 records=[]
 for line in text.splitlines():
  h=re.match(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4}) (.*?) pct=(-?\d+) (\S+)$',line)
  if h:records.append(dict(time=dt.datetime.strptime(h[1],'%Y-%m-%d %H:%M:%S %z'),source=h[2],pct=int(h[3]),event=h[4]));continue
  if records and line.startswith('debug.') and ': ' in line:
   k,v=line[6:].split(': ',1);records[-1][k]=int(v) if v.lstrip('-').isnumeric() else v
 return records
def report(records):
 before=None;cycles=0
 for r in records:
  if r['event']=='source+15':print('供电',r['source'],r.get('phx_pm_race_idle_cap'),'MHz',r.get('phx_pm_gfxoff_delay_ms'),'ms')
  if 'WillSleep' in r['event']:before=r
  if r['event']!='wake+20' or before is None:continue
  b=before;before=None
  if r.get('phxs0ix_sleeps',-1)!=b.get('phxs0ix_sleeps',-3)+1:print('睡眠计数不连续，跳过');continue
  cycles+=1
  print('周期',cycles,b['source'],'→',r['source'],'内核睡眠毫秒',r.get('phxs0ix_last_ms'))
  if min(b['pct'],r['pct'])>=0:print('电量',b['pct'],'→',r['pct'])
  print('最近硬件驻留 ms',r.get('phxs0ix_s0i3_last_ms'),'阻塞',r.get('phxs0ix_blockers'))
  print('D3hot',r.get('phxs0ix_d3hot_count'),'DCN rc',r.get('phx_pm_dcn_s0i3_rc'),'VCN',r.get('phxvcn'),'MMVM',r.get('phxmmvm'),'零拷贝',r.get('phxfb_zerocopy'))
  for k in ('phxfb_zc_flips','nvaccel_iop_ok','phxfb_zc_faults','nvaccel_iop_fail','phx_hang_kills'):
   if k in r and k in b:print(k,'变化',r[k]-b[k])
 if not cycles:print('等待完整自然睡醒样本')
 return cycles
if __name__=='__main__':report(parse((root/'events.txt').read_text()))
