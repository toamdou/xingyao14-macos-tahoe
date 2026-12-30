from pathlib import Path as P
import subprocess as sp,hashlib
src=P(__file__).resolve().parent;d=src.parents[3]/'R36';base=src.parent/'R23/zcperm.sh'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='c144fa87adf29a5dfd85011b0de177d563062f573c899074b5b53585c8e14d9f'
s=base.read_text().replace('14 R23','14 R36').replace('failed=1\ntrap finish',(src/'fence.sh').read_text()+'\nfailed=1\ntrap finish')
a=s.index('    if [[ $frames = "$prev_frames" ]]');b=s.index('    prev_frames=$frames',a)
s=s[:a]+'''    dark=$(val phxfb_bl_dark); failed_frames=$(val nvaccel_iop_fail)
    [[ $failed_frames == 0 ]] || { say "IOP failure or unreadable counter";break; }
    ring=''
    if [[ $dark == 0 && $frames == "$prev_frames" ]];then
        ring=$(val phx_ring_diag) || { say "ring unavailable";break; }
    fi
    xy_fence_sample "$ring" "$frames" "$dark" || { say "unrecognised display or graphics sample";break; }
    if ((blocked == 1 || blocked == 12));then
        say "graphics wait intervals=$blocked frames=$frames dark=$dark flips=$(val phxfb_zc_flips) ${ring%% cmp*}"
    fi
    if ((blocked >= 12));then say "frame stall with unfinished graphics fence";break;fi
'''+s[b:]
s=s.replace('stale=0; cycle=', 'cycle=').replace('blocked=0; stale=0','blocked=0; prev_frames=$(val nvaccel_iop_ok)')
s=s.replace('sysctl -w debug.phxfb_zerocopy=1 >/dev/null || break','sysctl -w debug.phxfb_zerocopy=1 >/dev/null && [[ $(val phxfb_zerocopy) == 1 ]] || break')
s=s.replace('failed=1\ntrap finish', '''while [[ $(val phxfb_bl_dark) == 1 ]];do
    ready && [[ ! -e $G/zcperm-disable && ! -e $G/phxboot-off ]] || exit 1
    sleep 5
done
resume_safe || { say "display not ready";exit 1; }
failed=1
trap finish''')
p=d/'zcperm.sh';p.write_text(s);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
