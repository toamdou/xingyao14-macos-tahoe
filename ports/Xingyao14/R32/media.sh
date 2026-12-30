# Called from watch_vcn with one already-cached status line. No register pokes.
xy_track_ring(){
    local s=$1 pair='' log=$G/vcnup/stall.log
    if [[ $s =~ RPTR[[:space:]](0x[[:xdigit:]]+)[[:space:]]WPTR[[:space:]](0x[[:xdigit:]]+) ]]; then
        if [[ ${BASH_REMATCH[1]} != "${BASH_REMATCH[2]}" ]];then pair=${BASH_REMATCH[1]}/${BASH_REMATCH[2]};fi
    fi
    if [[ $pair != "${xy_ring:-}" || -z $pair ]]; then
        xy_ring=$pair; xy_still=0
    else xy_still=$((${xy_still:-0}+1)); fi
    if [[ $s == 'vcn 1 stuck 1 '* || ${xy_still:-0} == 1 ]];then
        ((now-${xy_dump:-0}>=60)) || return 0
        xy_dump=$now
        [[ ! -L $log ]] || return 0
        if [[ -f $log && $(stat -f %z "$log") -gt 262144 ]];then mv -f "$log" "$log.old";fi
        (umask 077; printf '%s %s\n' "$now" "$s"; sysctl debug.phxmmvm_stat debug.phx_pm_state debug.phx_pm_gfxoff_state debug.phx_ring_diag debug.phx_irq_stat debug.nvaccel_iop_fail) >> "$log" 2>&1
    fi
}
