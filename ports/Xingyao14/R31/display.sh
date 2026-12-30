# Called inside the existing display block after both boot guards.
xy_drr_idle(){
    local ms current
    [[ $drr == 1 && $hz == 0 && $(readval phxfb_drr) == 1 && $(readval phxfb_drr_hz) == 0 ]] || return 0
    case $src in
        *'Battery Power'*) ms=400 ;;
        *'AC Power'*) ms=600 ;;
        *) return 0 ;;
    esac
    current=$(readval phxfb_drr_idle_ms) || return 1
    [[ $current =~ ^[0-9]+$ ]] || return 1
    [[ $current != "$ms" ]] || return 0
    sysctl -w "debug.phxfb_drr_idle_ms=$ms" >/dev/null && [[ $(readval phxfb_drr_idle_ms) == "$ms" ]]
}
