from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,shutil,sys,os,plistlib
root=Path(__file__).resolve().parents[1]
h=root/'Hotfix'
sh=str(Path(shutil.which('git')).parents[1]/'usr/bin/sh.exe') if os.name=='nt' else '/bin/bash'
for p in h.rglob('*'):
 if p.suffix in ('.sh','.command'):subprocess.run([sh,'-n',str(p)],check=True)
 if p.suffix=='.plist':plistlib.loads(p.read_bytes())
for line in (h/'runtime.sha256').read_text().splitlines():
 digest,name=line.split()
 assert hashlib.sha256((h/name).read_bytes()).hexdigest()==digest
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);g=d/'gpu';(g/'ctl').mkdir(parents=True);(g/'hdmi').mkdir()
 (g/'ctl/zerocopy').write_text('0\n');(g/'zerocopy-off').touch()
 z=zipfile.ZipFile(sys.argv[1])
 orig={}
 for name in ['phxboot.sh','phxcppcd.sh','xy-display.sh','hdmi/hdmid.sh']:
  b=z.read(next(i for i in z.namelist() if i.endswith('/Support/gpu/'+name)))
  assert hashlib.sha256(b).hexdigest() in (h/'service.sh').read_text(),name
  (g/name).write_bytes(b);orig[name]=b
 shutil.copytree(g,d/'pristine')
 shutil.copytree(h/'runtime',d/'runtime')
 common=r'''
export PATH=/usr/bin:/bin:$PATH
uname(){ echo x86_64; }
sw_vers(){ echo 25G424; }
stat(){ if [[ "$2" = %u ]]; then echo 501; else echo "0 755"; fi; }
pgrep(){ if [[ $SCENARIO = ws && $(cat zc) = 1 ]]; then echo 23; else echo 22; fi; }
sysctl(){
case "$2" in
 kern.bootargs) echo xyphx=74 ;;
 kern.bootsessionuuid) echo uuid ;;
 debug.phxfb_zerocopy) cat zc ;;
 debug.phxfb_zerocopy=*) echo "${2#*=}" > zc; cat zc >> events ;;
 debug.phxfb_zc_faults) if [[ $SCENARIO = fault ]]; then cat zc; else echo 0; fi ;;
 debug.phx_hang_kills) echo 0 ;;
 debug.nvaccel_iop_ok) echo 10 ;;
esac
}
plutil(){ :; }
sync(){ :; }
launchctl(){ :; }
install(){ if [[ $SCENARIO = fail && $7 = runtime/xy-display.sh ]]; then return 1; fi; cp "$7" "$8"; }
mockhash(){ if [[ $# = 3 && "$3" = /* ]]; then
 cmp -s "$3" "$PWD/pristine/${3#*gpu/}" || return 1
 case "$3" in
''' + ''.join('*/'+k+') echo '+hashlib.sha256(v).hexdigest()+';;\n' for k,v in orig.items())+r'''
 esac
else echo mockcheck;fi; }
sleep(){ if [[ $1 = 90 && $SCENARIO != display ]]; then /usr/bin/sleep 1; fi; }
'''
 for name in ['service.sh','runtime/xy-display.sh','runtime/trial.sh']:
  s=(h/name).read_text(encoding='utf8').replace('if [[ $EUID != 0 ]]','if false').replace('/usr/bin/shasum','mockhash').replace('/bin/bash','/bin/sh').replace('/Users/Shared/gpu','$PWD/gpu').replace("'/Library/Application Support/Xingyao101'",'"$PWD/backup"').replace('/Library/LaunchDaemons/','$PWD/').replace('/var/run/','$PWD/').replace('/var/db/','$PWD/').replace('export PATH=/usr/bin:/bin:/usr/sbin:/sbin',common)
  (d/Path(name).name).write_bytes(s.encode())
 def run(script,*args,case='ok',ok=True):
  r=subprocess.run([sh,script,*args],cwd=d,env=dict(os.environ,SCENARIO=case),capture_output=True,timeout=25)
  assert (r.returncode==0)==ok,(case,r.stdout,r.stderr)
 def unchanged():assert all((g/n).read_bytes()==b for n,b in orig.items())
 (d/'zc').write_text('0')
 run('service.sh','install',case='fail',ok=False);unchanged()
 run('service.sh','install')
 run('service.sh','install',ok=False)
 assert (g/'ctl/xy101-profile').read_text().strip()=='balanced'
 run('service.sh','cool')
 assert (g/'ctl/xy101-profile').read_text().strip()=='cool'
 run('service.sh','speed')
 assert (g/'ctl/xy101-wifi').read_text().strip()=='speed'
 run('trial.sh',ok=False)
 (d/'zc').write_text('1')
 run('xy-display.sh',case='display')
 assert (d/'xy101.ready').read_text().strip()=='22 uuid'
 for case in ['fault','ws','stalled']:
  (d/'events').write_bytes(b'')
  run('trial.sh',case=case)
  assert (d/'events').read_text().split()[0]=='1' and (d/'zc').read_text().strip()=='0' and not (d/'xy101.trial').exists()
 run('service.sh','remove');unchanged()
 print('PASS syntax, R10 provenance, mocked failed install/rollback, install, duplicate, profile, readiness, fault/WS/stall fallback, restore')


