from pathlib import Path as P
import subprocess as sp
root=P(__file__).resolve().parents[4];d=root/'R47';g=P('/Users/Shared/gpu')
uid=sp.check_output(['dwarfdump','--uuid',d/'idle/build/PhxS0ix.kext/Contents/MacOS/PhxS0ix'],text=True).split()[1]
def save(n,a):
 p=d/n;p.write_text(a);p.chmod(0o755);sp.run(['bash','-n',p],check=True)
a=(root/'R43/r18-power.sh').read_text().replace('8AABDC19-D758-30E8-B48F-8CB1F1BEB1DB',uid).replace('board) dcn=3; vcn=0;', 'board) dcn=127; vcn=1;').replace('hint=0;d3=0;dcn=0;', 'hint=0;d3=0;dcn=0;vcn=0;').replace('reset_power(){','reset_power(){ setval phxs0ix_hpetfix 0 || :;').replace('  setval phx_pm_dcn_s0i3 "$dcn"','''  if [[ $dcn == 127 ]];then
   [[ $(val phxfb_zerocopy) == 0 && -f $G/zcperm-disable && -f $G/zerocopy-off && ! -e $G/xy47-domain-off ]] || { dcn=3;vcn=0; }
   for port in hdmi dp dp2;do if [[ -e $G/hdmi/xy-$port-verified ]];then dcn=3;vcn=0;fi;done
  fi
  if [[ $dcn == 127 ]];then setval phxs0ix_hpetfix 1;else setval phxs0ix_hpetfix 0;fi
  setval phx_pm_vcn_s0i3 "$vcn"
  setval phx_pm_dcn_s0i3 "$dcn"''').replace('sysctl debug.xy41_pad','sysctl debug.xy47_key debug.xy47_lamp debug.xy47_dptc debug.xy47_target debug.xy41_pad')
save('r18-power.sh',a)
a=(root/'R35/phxcppcd.sh').read_text().replace('No EC, GPE, ALIB or TDP writes.', 'Firmware THMM only, no direct SMU mailbox access.')
i=a.index('  # ---- 14.');j=a.index('        last_flight_ts=',i)
a=a[:i]+'''  # Healthy path reads only the cached hang counters.
  if [[ $woke == 0 ]]; then
    fr_hang=$(readval phx_hang_stat)
    if [[ $fr_hang =~ ^kills=([0-9]+) ]]; then
      fr_kills=${BASH_REMATCH[1]};fr_reason=''
      if [[ -n $last_hang_kills && $fr_kills -gt $last_hang_kills ]]; then
        fr_reason="kills:$last_hang_kills->$fr_kills"
      fi
      last_hang_kills=$fr_kills
      if [[ -n $fr_reason ]]; then
        fr_ring=$(readval phx_ring_diag);fr_awake=0
        [[ $fr_ring == *gc_awake=1* ]] && fr_awake=1
'''+a[j:]
a=a.replace('elapsed=-1','now=$(date +%s);elapsed=-1').replace('$(date +%s) - boot','now - boot').replace('    now=$(date +%s)\n    woke=0','    woke=0')
i=a.index('    dynamic=0; tc=0; healthy=0');j=a.index('            tc=0',i)
a=a[:i]+'''    dynamic=0; tc=0; healthy=0
    fields=$(sysctl -n debug.phx_pm_state debug.phx_hang_kills debug.nvaccel_iop_fail debug.phxfb_zc_faults debug.nvaccel_iop_ok debug.phxs0ix_clpc debug.phx_pm_soc_temp 2>/dev/null) || fields=''
    read -r pm kills fails faults frames clpc_now raw <<< "${fields//$'\\n'/ }"
    if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $pm:$kills:$fails:$faults == 1:0:0:0 && $frames =~ ^[1-9][0-9]*$ ]];then healthy=1;fi
    if [[ $clpc_now =~ ^[012]$ ]];then
        if [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $pm == 1 ]];then
'''+a[j:]
a=a.replace('        if [[ $(readval phxs0ix_clpc) = 2 ]]; then dynamic', '''        if ((woke));then thmm_after=$((now+8));thmm_last='';fi
        if ((healthy && now>=${thmm_after:-0})) && [[ $profile != firmware ]];then
            target=0
            if [[ $tier == eco || $xy_profile == cool || $low_power == 1 || $profile == lid ]] || ((tc>=85));then target=1
            elif [[ $tier =~ ^(auto|sprint)$ && $xy_profile != original ]];then
                if ((ac==0));then target=1;elif [[ $tier == sprint && $profile == performance ]];then target=2;fi
            fi
            [[ ! -e $G/xy47-thermal-off ]] || target=0
            key=$target:$profile:$ac
            if [[ ${thmm_last:-} != "$key" && ( $target != 0 || -n ${thmm_last:-} || $ac == 0 ) ]];then
                if sysctl -w "debug.xy47_thmm=$target" >/dev/null 2>&1;then thmm_last=$key;else thmm_after=$((now+60));fi
            fi
        fi
        if [[ $(readval phxs0ix_clpc) = 2 ]]; then dynamic''')
save('phxcppcd.sh',a)
i=a.index('    thermal=$(readval xy6_profile)');j=a.index('          1) profile=',i)
a=a[:i]+'''    thermal=$(readval xy47_ftvl)
    profile=firmware
    if [[ $thermal =~ ^[123]$ ]];then
        case "$thermal" in
'''+a[j:]
a=a.replace('thmm_last=\'\';fi','thmm_last=wake;fi').replace('|| $ac == 0 )','|| $ac == 0 || $(readval xy47_thmm) =~ ^[12]$ )')
save('phxcppcd.sh',a)
