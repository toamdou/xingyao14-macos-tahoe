from pathlib import Path
import hashlib,plistlib
src=Path('Xingyao14-780M-R10-public/runtime')
dst=Path('R10.1/Hotfix/runtime')
def replace(s,x,y):
 assert s.count(x)==1,x
 return s.replace(x,y)
s=(src/'phxcppcd.sh').read_text(encoding='utf8')
assert hashlib.sha256(s.encode()).hexdigest()=='19a4f728a65a42f6c64e84f9507479f43d433bbc7b0cbe929989f8df67086521'
# The only writer of 1 is the foreground experiment. A stale token never arms anything.
s=s[:s.index('    zc=$(getctl zerocopy)')]+'''    last_zc=0
    if [[ $(readval phxfb_zerocopy) = 1 ]]; then
        local until=0 owner=0
        if [[ -f /var/run/xy101.trial ]]; then
            read -r until owner < /var/run/xy101.trial || until=0
        fi
        if [[ $until =~ ^[0-9]{10}$ && $owner =~ ^[1-9][0-9]*$ ]] &&
           (( until > now && until <= now+90 )) && kill -0 "$owner" 2>/dev/null &&
           [[ $(readval phxfb_zc_faults) = 0 ]]; then last_zc=trial
        else
            sysctl -w debug.phxfb_zerocopy=0 || last_zc=unknown
        fi
    fi
'''+s[s.index('    req=$(getctl vcn)'):]
# R10 has two independent IRQ writers and a second hang recorder. Keep one of each.
s=s[:s.index('  # ---- 11. Opt-in')]+s[s.index('  # ---- 14. Zero-GFXOFF'):]
s=s[:s.index('        gate_and_media\n')+len('        gate_and_media\n')]+s[s.index('        cap=$(getctl gpu-cap)'):]
s=replace(s,'    mode=$(getctl cppc-mode)','''    xy_profile=$(getctl xy101-profile)
    # Only adjust AC policy after startup. Do not override Fn performance, lid or low power.
    if ((elapsed>=90)) && [[ $src = *"AC Power"* && $epp = 128 && $profile != performance ]]; then
        case "$xy_profile" in
            balanced) epp=160 ;;
            cool) epp=192 ;;
        esac
    fi
    mode=$(getctl cppc-mode)''')
s=replace(s,'        cap=$(getctl gpu-cap)','''        cap=$(getctl gpu-cap)
        if [[ $xy_profile = cool && ( -z $cap || $cap = auto ) && $profile != performance ]]; then cap=eco; fi''')
s=replace(s,'*) hw=$(readval phxfb1_hw)','''*) hw=0
               if [[ $only_panel != 1 ]]; then hw=$(readval phxfb1_hw); fi''')
s=replace(s,'since=0\n','''only_panel=0
case " $(sysctl -n kern.bootargs) " in *" phxfb2=0 "*) only_panel=1;; esac
since=0
''')
s=replace(s,'    sleep 5\ndone','''    # Keep the original cadence while starting and during the optional test.
    if ((elapsed>=120)) && [[ $last_zc = 0 && $xy_profile != original ]]; then sleep 8; else sleep 5; fi
done''')
s=replace(s,'debug.phx_pm_throttler debug.phx_pm_apu_mw debug.phx_pm_updates','debug.phx_pm_throttler debug.phx_pm_apu_mw debug.phx_pm_updates debug.phx_pm_gfxoff_state debug.phx_pm_gfx_allows')
s=s.replace('if ((woke)); then last=""','if ((woke)); then last_irq=""; last=""')
(dst/'phxcppcd.sh').write_bytes(s.encode())
# Exit before creating locks or waiting for external HW if the active OC profile has no extra head.
h=(src/'hdmi/hdmid.sh').read_text(encoding='utf8')
h=replace(h,'cd "$D" || exit 1','''case " $(sysctl -n kern.bootargs) " in *" phxfb2=0 "*) exit 0;; esac
cd "$D" || exit 1''')
(dst/'hdmid.sh').write_bytes(h.encode())
PY=dst/'trial.plist'
PY.write_bytes(plistlib.dumps(dict(Label='local.xingyao.zc90',ProgramArguments=['/bin/bash','/Library/Application Support/Xingyao101/trial.sh'],RunAtLoad=False,KeepAlive=False,ProcessType='Background',StandardOutPath='/var/log/xy101-trial.log',StandardErrorPath='/var/log/xy101-trial.log')))

# AX210: separate peer-to-peer policy from CPPC, respect explicit R10 on/off.
p=dst/'phxcppcd.sh'
s=p.read_text(encoding='utf8')
i=s.index('    awdl=$(getctl awdl)')
j=s.index('    if ((elapsed>=90))',i)
s=s[:i]+'''    awdl=$(getctl awdl)
    case "$(getctl xy101-wifi)" in
        speed) link=down ;;
        sharing) link=up ;;
        *) case "$awdl" in
          on) link=up ;;
          off) link=down ;;
          *) if [[ $src = *Battery* || $xy_profile != original ]]; then link=down; else link=up; fi ;;
        esac ;;
    esac
    if [[ $link != "$last_awdl" || $woke = 1 || $((now/30)) != "$awdl_check" ]]; then
        awdl_check=$((now/30))
        flags=$(ifconfig awdl0 2>/dev/null | head -1)
        actual=down
        if [[ $flags = *"<UP,"* || $flags = *",UP,"* ]]; then actual=up; fi
        last_awdl=missing
        if [[ -n $flags ]]; then
            if [[ $actual = "$link" ]] || ifconfig awdl0 "$link" 2>/dev/null; then last_awdl=$link; else last_awdl=failed; fi
        fi
    fi
'''+s[j:]
s=s.replace('last_awdl=""\nlast_boost','last_awdl=""\nawdl_check=-1\nlast_boost')
s=s.replace('&& ifconfig awdl0 up; then mapped=up;', '; then last_awdl=""; mapped=up;')
p.write_bytes(s.encode())
