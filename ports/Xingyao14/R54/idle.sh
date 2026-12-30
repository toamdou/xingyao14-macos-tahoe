# Share xywake's save slot. Never release a slot acquired by another owner.
xy54_idle(){
    [[ -f $ctl/key-idle || ${park54:-0} == 1 ]] || return 0
    local delay idle state
    delay=$(getctl key-idle)
    case $delay in 5|15|30|60|300|0) ;; *) delay=0;; esac
    if [[ $woke == 1 ]];then park54=0;return 0;fi
    [[ $healthy == 1 && $profile != lid && ! -e /var/run/xy51-display && ! -e $G/xy47-lamp-off && $(readval phxfb_bl_dark) == 0 && $(readval phx_pm_ms) -gt 0 ]] || return 0
    state=$(readval xy47_lamp) || return 0
    [[ ${park54:-0} == 1 || $delay != 0 ]] || return 0
    idle=$(ioreg -r -c IOHIDSystem -d1 | awk '/"HIDIdleTime" = [0-9]+/{if(!n++||$3<m)m=$3} END{if(n)print int(m/1000000000)}')
    [[ $idle =~ ^[0-9]+$ ]] || return 0
    if [[ ${park54:-0} == 1 ]];then
        if [[ $state == -1 ]];then park54=0
        elif ((delay==0 || idle<delay)) || [[ $(readval xy24_kb) != 0 ]];then
            park54=0;sysctl -w debug.xy47_lamp=0 >/dev/null || park54=-1
        fi
    elif [[ ${park54:-0} == 0 && $state == -1 && $delay != 0 && $idle -ge $delay && $(readval xy24_kb) =~ ^[12]$ ]];then
        park54=-1
        if sysctl -w debug.xy47_lamp=1 >/dev/null && [[ $(readval xy47_lamp) =~ ^[12]$ && $(readval xy24_kb) == 0 ]];then park54=1;fi
    fi
}
