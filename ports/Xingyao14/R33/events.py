"""Correlate off/on, match, and loginwindow success without storing raw records."""
import datetime as dt,re,subprocess as sp
from pathlib import Path as P
root=P(__file__).resolve().parents[4]
def events():
 entries=[]
 for cmd in (['/usr/bin/python3','-IB',root/'R30/trace.py'],['/usr/bin/log','show','--style','compact','--last','6h','--info','--predicate','process == "loginwindow" AND eventMessage CONTAINS "screenIsUnlocked"']):
  with sp.Popen(cmd,stdout=sp.PIPE,text=True,errors='replace') as p:
   for line in p.stdout:
    m=re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?) (.*)',line)
    if not m:continue
    t=dt.datetime.fromisoformat(m[1]);ev=m[2].split(' ')[0]
    if 'com.apple.sessionagent.screenIsUnlocked' in line:ev='unlocked'
    if ev in ('off','on','match','miss','unlocked','stop','request'):entries.append((t,ev))
   if p.wait():raise RuntimeError('trace failed')
 return sorted(entries)
def correlate(rows):
 off=on=match=None;miss=0
 for t,e in rows:
  if e=='off':off=t;on=match=None;miss=0
  elif e=='miss':miss+=1;match=None
  elif e=='on' and off and not on:on=t
  elif e in ('request','stop'):match=None
  elif e=='match' and on:match=t
  elif e=='unlocked' and on:
   delta=(t-match).total_seconds() if match else None
   yield on,(on-off).total_seconds(),miss,delta if delta is not None and 0<=delta<=2 else None
   off=on=match=None
if __name__=='__main__':
 for on,seconds,miss,delay in correlate(events()):print(on,'off_s',seconds,'misses',miss,'match_to_unlock_s',delay)
