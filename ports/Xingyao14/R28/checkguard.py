from pathlib import Path as P
import subprocess as sp
s=P('payload/bringup5.sh').read_text();s=s[s.index('FB_PHYS=$(fb_number'):s.index('if (( FB_PHYS ==')]
for v in (82,85,87):
 for bad in ('ok','size','bar','mc','uuid','cu','rb'):
  vals={'phx-fb-phys':0x100000000,'phx-fb-size':0x80000000,'phx-fb-aper-len':0x10000000,'phx-fb-mc-base':0x8000000000,'phx-build':v,'phx-topology-cu':12,'phx-topology-rb':4}
  if bad not in ('ok','uuid'):vals[dict(size='phx-fb-size',bar='phx-fb-aper-len',mc='phx-fb-mc-base',cu='phx-topology-cu',rb='phx-topology-rb')[bad]]=0
  uid='bad' if bad=='uuid' else ('A5CDB962-978A-3C2E-AE39-0F8E741369BF' if v==82 else 'C23E3623-64D4-355A-9F49-501E7452E314')
  cmd='fb_number(){ case $1 in '+''.join(k+') echo '+str(x)+';; ' for k,x in vals.items())+'esac; }\nkmutil(){ echo org.drip.PhxBringup '+uid+'; }\n'+s
  ok=sp.run(['bash','-eu','-c',cmd],capture_output=True).returncode==0
  assert ok==(v in (82,85) and (bad=='ok' or (v==82 and bad in ('cu','rb')))),(v,bad)
print('21 guard tests PASS')
