"""Generate the wake containment policy from the exact R54 release."""
from pathlib import Path
from hashlib import sha256
import subprocess
root=Path(__file__).resolve().parents[4]
original=(root/'R54/phxcppcd.sh').read_bytes()
if sha256(original).hexdigest()!='1db9a5b56ac9e83d8422b4f59bcb433f9d82b48864b8948c5cff8d15fa92f214':raise RuntimeError('R54 policy changed')
lines=original.decode().splitlines(True)
del lines[495:507]
text=''.join(lines).replace('req=$(getctl gfxoff)','req=$(getctl gfxoff); if [[ -e /var/db/xy51-display.pending ]];then req=0;fi')
if 'xy47_thmm' in text:raise RuntimeError('THMM not isolated')
subprocess.run(['bash','-n'],input=text,text=True,check=True)
if __name__=='__main__':
 assert text==(Path('/Users/Shared/gpu')/'phxcppcd.sh').read_text()
 print('wake containment policy matches')
