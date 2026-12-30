# gq[1] is retired at submission. pend includes completed entries until q.head advances.
# Compare decimal strings without signed Bash arithmetic on uint64_t sequence numbers.
xy_fence_sample(){
    local LC_ALL=C ring=$1 frames=$2 dark=$3 completed oldest next
    local pattern='^gfx\(r=1 pend=([0-9]+) wptr=([0-9]+) done=([0-9]+) f=([0-9]+) old=([0-9]+)/v([0-9]+)\)'
    [[ $frames =~ ^[0-9]+$ && $dark =~ ^[01]$ ]] || return 1
    if [[ $dark == 1 || $frames != "$prev_frames" ]];then
        pending='';blocked=0;return 0
    fi
    [[ $ring =~ $pattern ]] || return 1
    completed=${BASH_REMATCH[4]};oldest=${BASH_REMATCH[5]}
    next="${BASH_REMATCH[3]}/$completed/$oldest/${BASH_REMATCH[6]}"
    if [[ ${BASH_REMATCH[1]} == 0 || ${#completed} -gt ${#oldest} || ( ${#completed} -eq ${#oldest} && ( $completed == "$oldest" || $completed > $oldest ) ) ]];then
        pending='';blocked=0;return 0
    fi
    if [[ $pending == "$next" ]];then blocked=$((blocked+1));else blocked=0;fi
    pending=$next
}
