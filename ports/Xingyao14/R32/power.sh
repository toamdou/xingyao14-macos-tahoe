# Apply only after the boot canary, on the verified P916F FADT path.
xy_runtime(){
    local mode target wlan status
    [[ -f $ctl/ax210-aspm && ! -e $G/r18-power-off ]] || return 0
    [[ $(readval phxs0ix_ready) == 1 && $(readval phxs0ix_cbase) == 1043 && $(readval phxs0ix_gpe_mask) == 2048 && $(readval phxs0ix_gpio_wake) == 1 ]] || return 0
    if [[ -f $ctl/ax210-aspm ]];then
        wlan=$(getctl ax210-aspm)
        case $wlan in on) target=1;; off) target=0;; *) return 1;; esac
        status=$(readval xy32_ax210) || return 0
        if [[ $status != "$target" && ${xy_aspm_last:-} != "$target:$cycle" ]];then
            xy_aspm_last="$target:$cycle"
            sysctl -w "debug.xy32_ax210=$target" >/dev/null && [[ $(readval xy32_ax210) == "$target" ]] || return 1
        fi
    fi
}
