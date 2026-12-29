from pathlib import Path as P
import sys,re
h=P(__file__).resolve().parent
sys.path.insert(0,str(h.parent/'R23'))
import report,deploy
new='CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36'
def assess(r):
 if 'xy24_usb' not in r:return '旧版样本'
 out=[]
 for did in ['15b9','15ba']:
  m=re.search(did+'=([0-9a-f]+)',r['xy24_usb']);v=int(m[1],16) if m else 65536
  out.append(did+(' 未读到' if v>=65535 else ' D'+str(v&3)))
 out.append('待机进入/退出 '+str(r.get('xy24_entered'))+'/'+str(r.get('xy24_exited')))
 out.append('键盘档位 睡前/唤醒/20秒 '+ '/'.join(str(r.get('xy24_kb'+x,'?')) for x in ['_sleep','_wake','']))
 us=re.search(r's0i3=\d+\((\d+)us\)',r.get('phxs0ix_stat',''))
 out.append('硬件驻留 '+(us[1]+' µs' if us else str(r.get('phxs0ix_s0i3_last_ms','?'))+' ms'))
 out.append('阻塞 '+str(r.get('phxs0ix_blockers','?')))
 return ' · '.join(out)
if __name__=='__main__':
 m=deploy.m
 if new in m.read('kmutil','showloaded').upper():m.IDS[1]=new
 else:print('R24 尚未实载')
 p=h.parent/'R23/events.txt';records=report.parse(p.read_text());before=None
 for r in records:
  if r['event']=='source':before=None
  if 'WillSleep' in r['event']:before=r
  if r['event']=='wake+20' and before:
   if r.get('phxs0ix_sleeps',-1)==before.get('phxs0ix_sleeps',-3)+1:print(r['time'],assess(r))
   before=None
 report.report(records);deploy.check()
