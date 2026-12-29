# P916F: use pmset and live CPPC rankings, never the Wujie EC address.
xy_policy(){
 local fg=0 normal=0 cnt=0 cap=0 dr=1500
 if [[ $1 == 2 && $2 == 2 && $3 == *'Battery Power'* ]]; then
    dr=400
    case $4 in auto) fg=180; normal=152;; eco) fg=168; normal=145;; sprint) ;; *) echo '0 0 0 0 1500';return;; esac
    case $5 in
      auto|'') case $4 in eco) cnt=2;cap=84;; auto) cnt=1;cap=108;; esac;;
      1|2) cnt=$5;cap=108;; 2-eco) cnt=2;cap=84;;
    esac
 fi
 echo "$cnt $cap $fg $normal $dr"
}
xy_apply(){
 local count cap fg nm dr plan
 [[ $(readval phxs0ix_ecore_cnt) =~ ^[012]$ ]] || return 0
 local live=1
 if [[ $want == 2 && $choose == 2 && $(readval phxs0ix_clpc) == 2 && $(readval phxs0ix_choose_cpu) == 2 && $(readval phxs0ix_clpc_ac) == 0 && $(readval phxs0ix_clpc_stat) =~ ready=16([[:space:],]|$) ]]; then live=2; fi
 plan=$(xy_policy "$live" "$choose" "$src" "$tier" "$(getctl ecore)")
 if [[ ${xy_prev:-} == "$plan" && $woke = 0 && "$(readval phxs0ix_ecore_cnt) $(readval phxs0ix_ecore_max_perf) $(readval phxs0ix_clpc_dc_max_fg) $(readval phxs0ix_clpc_dc_max_norm) $(readval phxfb_drr_idle_ms)" == "$plan" ]]; then return 0; fi
 read -r count cap fg nm dr <<< "$plan"
 xy_prev=''
 sysctl -w debug.phxs0ix_ecore_cnt=0 >/dev/null &&
 sysctl -w "debug.phxs0ix_clpc_dc_max_fg=$fg" "debug.phxs0ix_clpc_dc_max_norm=$nm" "debug.phxs0ix_ecore_max_perf=$cap" "debug.phxfb_drr_idle_ms=$dr" >/dev/null &&
 sysctl -w "debug.phxs0ix_ecore_cnt=$count" >/dev/null &&
 [[ $(readval phxs0ix_ecore_cnt) == "$count" && $(readval phxs0ix_ecore_max_perf) == "$cap" && $(readval phxs0ix_clpc_dc_max_fg) == "$fg" && $(readval phxs0ix_clpc_dc_max_norm) == "$nm" && $(readval phxfb_drr_idle_ms) == "$dr" ]] || { sysctl -w debug.phxs0ix_ecore_cnt=0 debug.phxs0ix_ecore_max_perf=0 debug.phxs0ix_clpc_dc_max_fg=0 debug.phxs0ix_clpc_dc_max_norm=0 debug.phxfb_drr_idle_ms=1500 >/dev/null;return 1; }
 xy_prev=$plan
}
