"""Build local candidates from an exact R28 payload. Never install or start services."""
from pathlib import Path as P
import hashlib,subprocess as sp,sys
here=P(__file__).resolve().parent
base,out=map(lambda x:P(x).resolve(),sys.argv[1:])
if out==base or not out.is_dir() or any(out.iterdir()):raise ValueError('need empty output directory')
def source(name,digest):
 data=(base/name).read_bytes()
 if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
 return data.decode()
def write(name,data):
 f=out/name;f.write_text(data);sp.run(['bash','-n',f],check=True);f.chmod(0o755)
s=source('phxcppcd.sh','30884d013d0932ac9e484c7a70b81840c6df92b8eb39125887b74588c718dd72')
a=s.index('xy_policy(){');b=s.index('apply_clpc(){',a)
p=s[a:b].replace(' dr=1500','').replace('    dr=400\n','').replace('0 0 0 0 1500','0 0 0 0').replace(' $dr"','"').replace(' nm dr ',' nm ')
p=p.replace(' && $(readval phxfb_drr_idle_ms) == "$dr"','').replace(' $(readval phxfb_drr_idle_ms)','').replace(' "debug.phxfb_drr_idle_ms=$dr"','').replace(' debug.phxfb_drr_idle_ms=1500','')
if 'drr' in p or '$dr' in p:raise ValueError('CPU/display coupling')
s=s[:a]+p+(here/'display.sh').read_text()+s[b:]
needle='then sysctl -w "debug.phxfb_drr=$drr" >/dev/null; fi'
if s.count(needle)!=1:raise ValueError('DRR guard')
write('phxcppcd.sh',s.replace(needle,needle+'\n            xy_drr_idle || echo "DRR idle readback failed"'))
s=source('hdmid.sh','7bac45a73b2247c3ab4e3386ca627f1ad77982fa7e10bd882562703983488f46')
s=s.replace('cleanup_hdmid() {','''idle_pid=''
cleanup_hdmid() {
  if [[ -n $idle_pid ]]; then kill "$idle_pid" 2>/dev/null || :; fi''')
needle='      sleep 2; continue\n    fi\n  elif [ $lit = 1 ]'
if s.count(needle)!=1:raise ValueError('idle branch')
s=s.replace('  [[ -f $D/xy-hdmi-verified ]] || exit 0','  [[ -f $D/xy-hdmi-verified && ! -L $D/xy-hdmi-verified && $(stat -f %u $D/xy-hdmi-verified) = 0 ]] || exit 0')
s=s.replace(needle,'''      if [[ $hot == 0 && $FIX == hdmi && -x ./xy-hdmi-idle ]]; then
        ./xy-hdmi-idle & idle_pid=$!
        wait "$idle_pid"; rc=$?; idle_pid=''
        if [[ $rc == 0 ]]; then n=0; continue; fi
      fi
'''+needle)
write('hdmid.sh',s)
sp.run(['clang','-O2','-Wall','-Werror',here/'idle.c','-o',out/'xy-hdmi-idle'],check=True)
