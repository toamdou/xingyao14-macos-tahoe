from pathlib import Path as P
import hashlib,os,sys,subprocess as sp,shutil,json
root=P(__file__).resolve().parent.parent
os.chdir(root)
backup=P('R22/before');manifest=P('R20/package/SHA256SUMS')
entries={'R16/Metal.command':'metal.py','R16/System.command':'upgrade.py','R17/Power.command':'check.sh','R18/System.command':'install.py','R20/EFI.command':'efi.py','R20/Recover.command':'recover.py','R20/ZeroCopy.command':'zc.py','R20/package/Manage.command':'manage.py','R21/Apply.command':'apply.py','R21/Wake.command':'wake.sh'}
paths=[P(k) for k in entries]+[manifest]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():sp.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=manifest.parent,stdout=sp.DEVNULL,check=True)
def restore():
 for f in paths:shutil.copy2(backup/f,f)
 verify()
if sys.argv[1:]==['undo']:
 if json.loads((backup/'after.json').read_text())!={str(f):sha(f) for f in paths}:raise SystemExit('scripts changed')
 restore();sys.exit()
verify();backup.mkdir(mode=0o700)
for f in paths:
 dest=backup/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
try:
 for path,exe in entries.items():
  f=P(path);s=f.read_text();a=s.index('osascript - ');b=s.index('\nAPPLESCRIPT\n',a)+len('\nAPPLESCRIPT\n');original=s[a:b]
  cmd=('/bin/bash ' if exe.endswith('.sh') else '/usr/bin/python3 -IB ')+exe+(' "$action"' if '"$action"' in original else '')
  if 'tee ' in original:cmd+=' 2>&1 | tee "$action.log"'
  label=next(line for line in original.splitlines() if 'with prompt' in line).split('with prompt ')[1].replace('" & (item 2 of argv) & "','${action}').strip('()"')
  if any(c in label.replace('${action}','') for c in '$`"\\'):raise ValueError(label)
  block='''if [[ -t 0 && -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} && $(/usr/bin/stat -f %u /dev/console) == "$(/usr/bin/id -u)" && ${XY_AUTH:-local} != gui ]]; then
    echo "'''+label+'''"
    /usr/bin/sudo -k -- '''+cmd+'''
else
'''+original+'fi\n'
  f.write_text(s[:a]+block+s[b:]);sp.run(['bash','-n',f],check=True)
  assert ('"$action"' in cmd)==('item 2 of argv' in original)
 m=manifest.read_text();f=manifest.parent/'Manage.command';manifest.write_text(m.replace(sha(backup/f)+'  Manage.command',sha(f)+'  Manage.command'));verify()
 (backup/'after.json').write_text(json.dumps({str(f):sha(f) for f in paths}));print('PASS',len(entries))
except BaseException:restore();raise
