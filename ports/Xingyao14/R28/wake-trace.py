"""Read current boot only. Print timestamps and sources, never key data or raw logs."""
from datetime import datetime
import subprocess as sp,re

def run(*args):return sp.check_output(args,text=True)
def sources():
 ids={}
 for row in run('hidutil','list').splitlines():
  cols=row.split()
  if len(cols)>=8 and cols[3:5]==['1','6'] and cols[6]=='PS2':ids[cols[5].lower().removeprefix('0x')]='PS2'
 tree=run('ioreg','-p','IOService').splitlines();depth=None
 for row in tree:
  d=row.find('+-o ')
  if d<0:continue
  if depth is not None and d<=depth:depth=None
  if '+-o TPDD  <class VoodooI2CDeviceNub' in row:depth=d
  m=re.search(r'<class AppleMultitouchDevice, id 0x([a-f0-9]+),',row)
  if depth is not None and m:ids[m[1]]='TPDD'
 return ids

def summarize(lines,ids):
 events=[];edges=[]
 for row in lines:
  if not re.match(r'^\d{4}-',row):continue
  time=datetime.strptime(row[:23],'%Y-%m-%d %H:%M:%S.%f')
  m=re.search(r'serviceID:(?:0x)?([a-f0-9]+)\b',row)
  if m and m[1] in ids:events.append((time,ids[m[1]]))
  if 'XYButton: display activity' in row:events.append((time,'GPIO0'))
  if 'PhxFB: backlight: display power ' in row:edges.append((time,'display power on' in row))
 for i,(t,on) in enumerate(edges):
  if not on:continue
  near=sorted(set(label for moment,label in events if abs((moment-t).total_seconds())<=.5))
  off=next((at for at,is_on in edges[i+1:] if not is_on),None)
  yield t,'+'.join(near) or 'unattributed',round((off-t).total_seconds(),3) if off else None

if __name__=='__main__':
 boot=int(re.search(r'sec = (\d+)',run('sysctl','-n','kern.boottime'))[1]);start=datetime.fromtimestamp(boot).strftime('%Y-%m-%d %H:%M:%S')
 pred='(process == "powerd" AND eventMessage CONTAINS "Created UserIsActive" AND eventMessage CONTAINS "serviceID:") OR (process == "kernel" AND (eventMessage CONTAINS "PhxFB: backlight: display power" OR eventMessage CONTAINS "XYButton: display activity"))'
 ids=sources();lines=run('/usr/bin/log','show','--style','compact','--start',start,'--predicate',pred).splitlines()
 print('PhxFB power on | nearby input (±500 ms) | seconds until off. Image and lock state unverified.')
 for t,src,seconds in summarize(lines,ids): print(t,src,seconds)
