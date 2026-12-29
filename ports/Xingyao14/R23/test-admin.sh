set -eu
export TMPDIR=$PWD/R23/tmp
sed '/    static func run(/,$d' XingyaoControlCenter/Sources/XingyaoControlCenter/LocalAdmin.swift > R23/tmp/script.swift
cat >> R23/tmp/script.swift <<'SWIFT'
}
print(LocalAdmin.script(CommandLine.arguments[1]))
SWIFT
swiftc -module-cache-path "$TMPDIR/test-modules" R23/tmp/script.swift -o R23/tmp/script
cd R23/tmp
python3 -IB - <<'PY'
import subprocess as sp
from pathlib import Path as P
for command in ["printf '%s\\n' 'epp 128' > '/Users/Shared/gpu/ctl/cppc-mode'",'echo "a b"; true',"echo 'x' && false"]:
 src=sp.check_output(['./script',command],text=True)
 sp.run(['bash','-n'],input=src,text=True,check=True)
 src=src.replace('/usr/bin/sudo -k -- /bin/sh -c','echo -n').replace('[[ -t 0','[[ 1 == 1').replace('$(/usr/bin/stat -f %u /dev/console)','$(/usr/bin/id -u)')
 P('test.command').write_text(src);out=sp.check_output(['bash','test.command'],text=True);assert out.endswith(command) and P('result').read_text()=='0'
print('PASS terminal quoting and completion')
PY
