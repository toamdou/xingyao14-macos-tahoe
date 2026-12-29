set -eu
source policy.sh
want=2; choose=2; src='Battery Power'; tier=auto; woke=0; phxs0ix_ecore_cnt=0; phxs0ix_clpc=2; phxs0ix_choose_cpu=2; phxs0ix_clpc_ac=0;phxs0ix_clpc_stat='cpus=16 ready=16 rt=0';fault=0
getctl(){ echo auto; }
readval(){ echo "${!1}"; }
sysctl(){ shift; for arg; do [[ $fault != 1 || $arg != debug.phxs0ix_ecore_max_perf=108 ]] || return 1;declare_arg=${arg#debug.};printf -v "${declare_arg%%=*}" '%s' "${declare_arg#*=}";done; }
xy_apply
[[ $phxs0ix_ecore_cnt == 1 && $phxfb_drr_idle_ms == 400 ]]
phxs0ix_ecore_cnt=0;xy_apply;[[ $phxs0ix_ecore_cnt == 1 ]]
phxs0ix_choose_cpu=1;xy_apply;[[ $phxs0ix_ecore_cnt == 0 ]]
phxs0ix_choose_cpu=2;phxs0ix_clpc_stat='ready=15';xy_apply;[[ $phxs0ix_ecore_cnt == 0 ]]
phxs0ix_clpc_stat='ready=16';tier=eco;xy_apply;[[ $phxs0ix_ecore_cnt == 2 ]]
fault=1;tier=auto;if xy_apply;then exit 1;fi
[[ $phxs0ix_ecore_cnt == 0 && $phxs0ix_clpc_dc_max_fg == 0 && $phxfb_drr_idle_ms == 1500 ]]
fault=0;xy_apply;src='AC Power';xy_apply;[[ $phxs0ix_ecore_cnt == 0 && $phxs0ix_clpc_dc_max_norm == 0 ]]
echo '7 apply tests passed'
sed -n '/^apply_clpc(){/,/^}/p' payload/phxcppcd.sh > tmp/mock-clpc.sh
source tmp/mock-clpc.sh
apply_clpc auto
[[ "$phxs0ix_clpc_epp_rt_dc $phxs0ix_clpc_epp_fg_dc $phxs0ix_clpc_epp_norm_dc $phxs0ix_clpc_epp_util_dc $phxs0ix_clpc_epp_bg_dc" == '16 48 136 184 192' ]]
[[ $phxs0ix_choose_pack == 1 && $phxs0ix_choose_bg_smt == 1 ]]
echo 'CLPC EPP and SMT passed'
