from pathlib import Path as P
import subprocess as sp,re
base=P('../R27/Wujie/scripts/macos/ext-display')
r={0x392d,0x3935,0x3936,0x3937,0x63d4,0x63d5,0x53d4,0x397b,0x55d7,0x55dd,0x160,0x5d2e,0x5410,0x3ae5,0x3ae6}
for p in base.glob('plan_edp_*.txt'):
 for line in p.read_text().splitlines():
  if line.startswith('w '):r.add(int(line.split()[1],16))
print(' '.join(map(hex,sorted(r))))
