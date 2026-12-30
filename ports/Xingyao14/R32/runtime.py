import sys,subprocess as sp,hashlib,shutil,tempfile
from pathlib import Path as P
src=P(__file__).resolve().parent
root=P(sys.argv[1]).resolve();out=root/'payload';gpu=P('/Users/Shared/gpu')
def put(name,s):
 p=out/name;p.write_text(s);p.chmod(0o755)
 if name.endswith('.sh'):sp.run(['bash','-n',p],check=True)
def once(s,a,b):
 if s.count(a)!=1:raise ValueError(a)
 return s.replace(a,b)
with tempfile.TemporaryDirectory(dir=root/'tmp') as t:
 sp.run(['python3','-IB',src.parent/'R31/prepare.py',root.parent/'R28/payload',t],check=True)
 s=(P(t)/'phxcppcd.sh').read_text();h=(P(t)/'hdmid.sh').read_text();shutil.copy2(P(t)/'xy-hdmi-idle',out)
# Alignment with the upstream sprint and eco EPP tables, using H255 CPPC rankings.
s=once(s,'16 48 144 208 248 -1 1','16 32 96 160 176 -1 1')
s=once(s,'32 96 192 224 248 -1 3','32 112 176 216 232 -1 3')
s=once(s,'watch_vcn(){',(src/'media.sh').read_text()+'\nwatch_vcn(){')
s=once(s,'last_watch=$now; status=$(readval phxvcn_stat)','last_watch=$now; status=$(readval phxvcn_stat)\n    xy_track_ring "$status"')
s=once(s,'stuck_count=0; last_watch=$now; return','xy_ring=; xy_still=0; stuck_count=0; last_watch=$now; return')
s=once(s,'if [[ $healthy = 1 && ! -d $G/.run/hdmid.lock ]]; then','if [[ $healthy = 1 && ! -d $G/.run/hdmid.lock && $(readval phx_pm_ms) -gt 0 ]]; then')
s=once(s,'watch_vcn(){',(src/'power.sh').read_text()+'\nwatch_vcn(){')
s=once(s,'        gate_and_media\n','        xy_runtime || echo "P916F power policy deferred"\n        gate_and_media\n')
put('phxcppcd.sh',s)
put('xyctl',(src/'maintenance.py').read_text())
a=h.index('[[ -z ${1:-}');b=h.index('cd "$D"',a);h=h[:a]+(src/'ports.sh').read_text()+h[b:]
h=once(h,'  [[ -f $D/xy-hdmi-verified && ! -L $D/xy-hdmi-verified && $(stat -f %u $D/xy-hdmi-verified) = 0 ]] || exit 0','  verified "$port" || exit 0')
h=once(h,'if ((hw & 128));','if verified dp && ((hw & 128));');h=once(h,'if ((hw & 2048));','if verified dp2 && ((hw & 2048));')
h=once(h,'if [ $vmax -gt 0 ]; then write_hdmi_file','if [ $vmax -gt 0 ] || [ $amax -gt 0 ]; then write_hdmi_file')
h=once(h,'  vcp $2 $v >/dev/null 2>&1 || return 1','''  vcp $2 $v >/dev/null 2>&1 || return 1
  local reply
  reply=$(vcp_read "$2")
  [[ $reply == "$v $3" ]] || return 1''')
h=once(h,'  [ -n "$act" ] && bright_apply','  [[ -n $act && ${lit:-0} == 1 && ${hpd:-0} == 1 && $dark == 0 ]] && bright_apply')
h=once(h,'if [ "$i" -gt 600 ]; then rm -rf "$LOCK_DIR" 2>/dev/null || true; i=0; fi','if [ "$i" -gt 600 ]; then exit 75; fi')
h=once(h,'rm -rf "$LOCK_DIR" 2>/dev/null || true; HELD_LOCK=0','rmdir "$LOCK_DIR" 2>/dev/null || true; HELD_LOCK=0')
h=once(h,'  verified "$port" || exit 0','  verified "$port" || exit 0\n  if [[ $(sysctl -n debug.phx_pm_ms 2>/dev/null) -le 0 || -e /var/db/vcnboot.pending ]]; then sleep 1; continue; fi')
put('hdmid.sh',h)
p=gpu/'hdmi/dp-on.sh';assert hashlib.sha256(p.read_bytes()).hexdigest()=='df501a9b35baa4832c0f59e284cd191efd04c93ecbfe454cbd920b8d74fdd195'
d=p.read_text();a=d.index('else echo "no plans');b=d.index('\nPMHZ=',a)
d=d[:a]+'''else echo "DP mode or EDID rejected"; exit 6; fi'''+d[b:]
d=once(d,'export DP_PORT','''case "$PIPE:$DP_PORT" in 2:2) key=dp;; 3:3) key=dp2;; *) exit 1;; esac
[[ -f xy-$key-verified && ! -L xy-$key-verified && $(stat -f %u xy-$key-verified) == 0 ]] || exit 1
[[ $E == "$RUN_DIR/hdmid-edid-$key.bin" && $PD == "$RUN_DIR/hdmid-plans-$key" ]] || exit 1
export DP_PORT''')
put('dp-on.sh',d)
for name in ['pmwatch.sh','cycles.sh']:put(name,(src.parent/'R31'/name).read_text())
def kext_id(path):return sp.check_output(['dwarfdump','--uuid',next((path/'Contents/MacOS').glob('*'))],text=True).split()[1]
shutil.copytree(root/'idle/build/PhxS0ix.kext',out/'PhxS0ix.kext',dirs_exist_ok=True)
r=(root.parent/'R28/payload/r18-power.sh').read_text()
for k in ('PhxS0ix.kext','XY74Panel.kext'):r=once(r,kext_id(root.parent/'R28/payload'/k),kext_id(out/k))
r=once(r,'$(val phxs0ix_oshint) == 1','$(val phxs0ix_oshint) =~ ^[01]$')
r=r[:r.index('policy(){')]+(src/'sleep.sh').read_text()+r[r.index('lastmode=invalid'):]
r=once(r,'debug.phxs0ix_s0i3_last_us debug.phx_wake_flags','debug.xy32_pep_stage debug.xy24_entered debug.xy24_exited debug.xy24_usb debug.phxs0ix_s0i3_last_us debug.phx_wake_flags')
put('r18-power.sh',r)
