from pathlib import Path as P
import os,sys,shutil
h=P(__file__).resolve().parent
sys.path.insert(0,str(h.parent/'R23'));import deploy as d
m=d.m
old=m.IDS[1];new='CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36'
m.IDS[1]=new;m.platform()
m.check(not d.running(m.J) and m.mask()==['0']*3 and m.sha(m.D)=='e6a9174f4d11931d4b518e0b5a95efe12328ac66b5e1167524269ec93bc5a0f2','baseline')
b=P('/var/root/Xingyao-R24-Power');b.mkdir(mode=0o700)
prev=b/'before.sh';shutil.copy2(m.D,prev);os.sync();m.check(m.sha(prev)==m.sha(m.D),'backup')
p=b/'power.sh';p.write_text(prev.read_text().replace(' '+old+' ',' ').replace('for id in ',f'grep -Ei "org[.]wujie14[.]PhxS0ix .*({old}|{new}) " <<< "$loaded" >/dev/null || exit 1\nfor id in '))
m.run('bash','-n',p)
try:
 d.write(m.D,p);m.run('launchctl','kickstart',m.J)
 m.check(d.wait(lambda:d.running(m.J) and m.mask()==['64','3','0'],15),'policy')
except BaseException:
 if d.running(m.J):m.run('launchctl','kill','SIGTERM',m.J);d.wait(lambda:not d.running(m.J),12)
 d.write(m.D,prev);raise
print('PASS',m.mask())
