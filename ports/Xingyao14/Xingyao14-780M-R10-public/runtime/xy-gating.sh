#!/bin/bash
# Enable the donor's CG/GFXOFF policy only after the VCN boot transaction.
set -u
G=/Users/Shared/gpu
[[ ! -e "$G/gfxoff-off" && ! -e "$G/phxboot-off" && ! -e /var/db/vcnboot.pending ]] || exit 0
if [[ $(sysctl -n debug.phx_pm_state 2>/dev/null) != 1 || $(sysctl -n debug.phx_hang_kills 2>/dev/null) != 0 ]]; then
    echo "SMU 未就绪或 GPU 异常，保留当前门控策略。"
    exit 0
fi
if sysctl -w debug.phx_pm_cg=1 debug.phx_pm_gfxoff=1 &&
   [[ $(sysctl -n debug.phx_pm_cg) = 1 && $(sysctl -n debug.phx_pm_gfxoff) = 1 ]]; then
    sleep 2
    sysctl debug.phx_pm_cg_state debug.phx_pm_gfxoff_state debug.phx_pm_gfx_allows
else
    echo "GFXOFF 请求失败，撤销门控。"
    sysctl -w debug.phx_pm_gfxoff=0 debug.phx_pm_cg=0
fi

