#!/bin/bash
set -eu
out=$(cd "$1" && pwd -P)
cd "$(dirname "$0")"
export TMPDIR="$out/tmp"
clang -fobjc-arc -O2 -Wall -Werror wifi.m -framework CoreWLAN -framework Foundation -o "$out/payload/xy-wifi-wake"
python3 -IB - "$out" <<'PY'
from pathlib import Path as P
import sys
out=P(sys.argv[1]);s=P('../R28/src/xywake.c').read_text()
s=s.replace('#include <limits.h>','#include <limits.h>\n#include <fcntl.h>').replace('static void power(', '#include "wake.h"\nstatic void power(').replace('        ++generation;','        ++generation;',1).replace('        panelSleep(armed);','        if(armed)beforeSleep(); else cancelJoin();\n        panelSleep(armed);').replace('        panelCancel();','        cancelJoin(); panelCancel();').replace('++generation; watchSpin','++generation; if(armed)afterWake(); watchSpin').replace('^{ finish(); exit(0);','^{ cancelJoin(); finish(); exit(0);')
assert s.count('afterWake();')==1 and s.count('beforeSleep();')==1
guard=P('../R28/src/Wake/guard.h').read_text().replace('com.apple.screenIsLocked','com.apple.sessionagent.screenIsLocked')
s=s.replace('#include "Wake/guard.h"',guard+'\n#include "display.h"').replace('    watchDisplay();','    watchDisplay();\n    syslog(LOG_NOTICE,"xywake IODisplayWrangler subscription rc=%d",xyDisplaySubscribe(port));')
(out/'tmp/xywake.c').write_text(s)
PY
clang -I. -I../R28/src -I../R28/src/Wake -DXY_PANEL_RESUME -fblocks -O2 -Wall -Werror "$out/tmp/xywake.c" -framework IOKit -framework CoreFoundation -o "$out/payload/xywake"
for f in xywake xy-wifi-wake;do codesign -fs - "$out/payload/$f";codesign --verify --strict "$out/payload/$f";done
"$out/payload/xy-wifi-wake" --check
