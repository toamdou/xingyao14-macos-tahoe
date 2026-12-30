#!/bin/bash
set -eu
base=$(cd "$1" && pwd -P)
cd "$(dirname "$0")"
tmp=$(mktemp -d "${TMPDIR:?}/xy31.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -IB prepare.py "$base" "$tmp"
clang -Wall -Werror -fsanitize=address,undefined -DTEST idle.c -o "$tmp/test"
"$tmp/test"
(cd "$tmp"; ./xy-hdmi-idle) && exit 1 || [[ $? == 2 ]]
export BLENDER_BIN=/usr/bin/printenv
unset PHX_MTL_DEVICE_NAME CYCLES_METAL_DISABLE_BINARY_ARCHIVES
[[ $(CYCLES_METALRT=1 bash cycles.sh PHX_MTL_DEVICE_NAME) == 'Apple M3 (Radeon 780M)' ]]
[[ $(CYCLES_METALRT=0 bash cycles.sh PHX_MTL_DEVICE_NAME) == 'Apple M2 (Radeon 780M)' ]]
[[ $(CYCLES_METALRT=1 bash cycles.sh CYCLES_METAL_DISABLE_BINARY_ARCHIVES) == 0 ]]
sed -n '/^xy_policy(){/,/^}/p; /^xy_apply(){/,/^}/p; /^xy_drr_idle(){/,/^}/p' "$tmp/phxcppcd.sh" > "$tmp/functions"
source "$tmp/functions"
readval(){ echo "${!1}"; }
getctl(){ echo auto; }
sysctl(){
    [[ $1 == -w ]] || return 1
    shift
    for pair;do
        local arg=${pair#debug.}
        if [[ $arg == phxfb_drr_idle_ms=* ]];then
            writes=$((writes+1)); [[ $reject == 0 ]] || return 1
        fi
        printf -v "${arg%%=*}" '%s' "${arg#*=}"
    done
}
reject=0; writes=0; drr=1; hz=0; phxfb_drr=1; phxfb_drr_hz=0; phxfb_drr_idle_ms=1500
src='Battery Power'; xy_drr_idle; xy_drr_idle; [[ $writes == 1 && $phxfb_drr_idle_ms == 400 ]]
src='AC Power'; xy_drr_idle; [[ $writes == 2 && $phxfb_drr_idle_ms == 600 ]]
src='Battery Power'; drr=0; xy_drr_idle; drr=1; hz=60; xy_drr_idle; hz=0; phxfb_drr_hz=60; xy_drr_idle
phxfb_drr_hz=0; phxfb_drr=0; xy_drr_idle; phxfb_drr=1; src=unknown; xy_drr_idle; [[ $writes == 2 ]]
src='Battery Power'; reject=1; if xy_drr_idle; then exit 1; fi
want=2; choose=2; tier=auto; woke=0; phxs0ix_ecore_cnt=0; phxs0ix_clpc=2; phxs0ix_choose_cpu=2; phxs0ix_clpc_ac=0;phxs0ix_clpc_stat='ready=16'
xy_apply; [[ $phxs0ix_ecore_cnt == 1 && $phxfb_drr_idle_ms == 600 ]]
reject=0; xy_drr_idle; tier=eco; xy_apply; [[ $phxs0ix_ecore_cnt == 2 ]]
phxs0ix_clpc_stat='ready=15'; xy_apply; [[ $phxs0ix_ecore_cnt == 0 && $phxfb_drr_idle_ms == 400 ]]
echo 'PASS HDMI masks and board gate, Cycles environment, DRR power changes, rejection, overrides and CPU isolation'
