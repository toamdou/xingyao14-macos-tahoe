"""Upgrade only the unsealed R37 maintenance launcher. Keep its original GUI path explicit."""
from pathlib import Path as P
import hashlib,os,subprocess as sp,sys
src=P(__file__).resolve().parent;root=src.parents[3];d=root/'R38';entry=root/'R37/System.command';backup=d/'System.command.before'
old='1cc8243a96c481d6010974220ca12ba422b450d64727a9602473b63b088ada2c'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not entry.is_symlink() and not backup.is_symlink()
if not backup.exists():
 assert digest(entry)==old
 with backup.open('xb') as f:f.write(entry.read_bytes())
assert digest(backup)==old
s=backup.read_text();a=s.index('osascript - ')
route='''if [[ $action == verify ]];then exec /usr/bin/python3 -IB update.py verify;fi
if [[ ${XY_SYSTEM_DIALOG:-0} != 1 ]];then
    [[ -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} && $EUID != 0 && $(stat -f %u /dev/console) == "$EUID" ]] || exit 2
    helper="$PWD/../R38/LocalAuth.command"
    echo "205cae225311c99a3ea0ae64a2fef533737b0dc1018b252dca0f40aac9ceac38  $helper" | shasum -a256 -c - >/dev/null
    if [[ -t 0 && -t 1 ]];then exec /bin/bash "$helper" 37 "$action";fi
    [[ $(sysctl -n debug.phxfb_bl_dark) == 0 ]] || exit 2
    if ioreg -n Root -d1 | grep -q 'CGSSessionScreenIsLocked"=Yes';then exit 2;fi
    echo "563c6a1ddfcb8354e88634c22032db521407ae07e8a7b256fcced5d60b96225e  ../R38/terminal.py" | shasum -a256 -c - >/dev/null
    /usr/bin/python3 -IB ../R38/terminal.py "$action"
    exit $?
fi
'''
new=s[:a]+route+s[a:]
if sys.argv[1:]==['undo']:
 assert entry.read_text()==new;new=s
else:
 assert not sys.argv[1:] and entry.read_text() in (s,new)
 for n in ['terminal.py','LocalAuth.command']:assert (src/n).read_bytes()==(d/n).read_bytes()
tmp=entry.with_suffix('.r38');tmp.write_text(new);tmp.chmod(0o600);sp.run(['/bin/bash','-n',tmp],check=True);os.replace(tmp,entry)
