race_policy(){
    mhz=0; quiet=1400; delay=30; burst=40; threshold=25
    if [[ $src = *'Battery Power'* && ${cap:-race} != race-max ]]; then mhz=1500; quiet=1000; delay=10; burst=48; threshold=40; fi
    if [[ $only_panel != 1 ]]; then
        local hw
        hw=$(readval phxfb1_hw)
        if [[ ! $hw =~ ^[0-9]+$ ]] || ((hw & 0x333)); then mhz=0; quiet=1400; delay=30; burst=40; threshold=25; fi
    fi
}
apply_race(){
    local key value
    local keys=(race_idle_cap up race_burst_subs race_fast_ms race_burst_busy gfxoff_fast)
    local values=("$quiet" 55 "$burst" 50 "$threshold" 1)
    local args=() i=0
    for key in "${keys[@]}"; do
        value=$(readval phx_pm_$key)
        [[ $value =~ ^[0-9]+$ ]] || return 1
        args+=("debug.phx_pm_$key=${values[$i]}"); i=$((i+1))
    done
    sysctl -w "${args[@]}" >/dev/null || return 1
    i=0
    for key in "${keys[@]}"; do
        [[ $(readval phx_pm_$key) == "${values[$i]}" ]] || return 1
        i=$((i+1))
    done
}
