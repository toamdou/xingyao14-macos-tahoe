#!/bin/bash
# Adapted phxcppcd. No EC, GPE, ALIB or TDP writes.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
G=/Users/Shared/gpu
case " $(sysctl -n kern.bootargs) " in *" xyphx=74 "*) ;; *) exit 0;; esac
[[ ! -e "$G/xy-first-boot" && ! -e "$G/cppc-off" ]] || exit 0
readval(){ sysctl -n "debug.$1" 2>/dev/null; }
sleeper=''
trap '[[ -z $sleeper ]] || kill "$sleeper" 2>/dev/null; exit 0' INT TERM
pause_tick(){ /bin/sleep "$1" & sleeper=$!; wait "$sleeper" || :; sleeper=''; }
dump_valid(){
    local dump
    dump=$(readval phx_cppc_dump) || return 1
    awk -v epp="$1" '
    $1 ~ /^[0-9]+$/ {
        if ($1 >= 16 || $8 !~ /^[0-9]+$/ || $9 !~ /^[0-9]+$/ || $10 !~ /^[0-9]+$/ || $11 !~ /^[0-9]+$/ || seen[$1]++ || $7!="|" || $8<1 || $8>$9 || $9>$10 || $10>$11 || $11>255) bad=1
        if (epp>=0 && ($2!=1 || $3!=$11 || $4!=$9 || $5!=0 || $6!=epp)) bad=1
        n++
    }
    END{exit !(n==16 && !bad)}' <<<"$dump"
}
verify_policy(){
    local tries
    for tries in 1 2 3; do
        dump_valid "$1" && return 0
        [[ $tries = 3 ]] || /bin/sleep 0.25
    done
    return 1
}
echo "=== $(date)"
for ((attempt=0;attempt<75;attempt++)); do
    [[ -e "$G/cppc-off" ]] && exit 0
    [[ $(readval phx_cppc_supported) = 1 ]] && break
    sleep 1
done
[[ $(readval phx_cppc_supported) = 1 && $(sysctl -n hw.logicalcpu) = 16 ]] || { echo "CPPC unavailable"; exit 0; }
[[ ! -e "$G/cppc-off" && ! -e "$G/phxboot-off" ]] || exit 0
dump_valid -1 || { echo "CPPC capabilities invalid, no writes"; exit 1; }
audit_done=0
last=""
last_idle=""; last_gpu=""
last_awdl=""
awdl_check=-1
last_boost=""
LIB=/Library/GPUBundles
last_vcn=full; last_repair=""; last_zc=""; woke=0
irq_tick=0; last_irq=""; last_kills=""; last_flight=0
# Runtime extensions to the pinned phxcppcd. The control directory stays root-owned.
gate_and_media(){
    local req zc faults current want mapped token cmd wifi
    [[ ! -d "$G/.run/hdmid.lock" && ! -e /var/db/vcnboot.pending && ! -e /var/db/phxboot.pending ]] || return
    req=$(getctl gfxoff)
    if [[ $req =~ ^[01]$ && $(readval phx_pm_gfxoff) != "$req" ]]; then
        if [[ $req = 1 ]]; then
            rm -f "$G/gfxoff-off"
            /bin/bash "$G/xy-gating.sh"
        else
            touch "$G/gfxoff-off"
            sysctl -w debug.phx_pm_gfxoff=0 debug.phx_pm_cg=0
        fi
    fi
    irq_req=$(getctl irq-fence)
    if [[ $irq_req = 1 ]]; then
        irq_tick=$((irq_tick+1))
        if [[ $last_irq != 1 ]]; then
            sysctl -w debug.phx_irq_fence=1 >/dev/null 2>&1 && last_irq=1
        elif (( irq_tick % 5 == 0 )); then
            irq_stat=$(readval phx_irq_stat)
            if [[ $irq_stat == *"cp_r0=0x0"* || $irq_stat == *"cp_me1=0x0"* ]]; then
                pm_up=$(readval phx_pm_updates)
                if [[ $pm_up =~ ^[0-9]+$ ]] && (( pm_up > 0 )); then sysctl -w debug.phx_irq_fence=1 >/dev/null 2>&1 || true; fi
            fi
        fi
    elif [[ $irq_req = 0 && $last_irq != 0 ]]; then
        sysctl -w debug.phx_irq_fence=0 >/dev/null 2>&1 && last_irq=0
    fi
    last_zc=0
    if [[ $(readval phxfb_zerocopy) = 1 ]]; then
        local until=0 owner=0
        if [[ -f /var/run/xy101.trial ]]; then
            read -r until owner < /var/run/xy101.trial || until=0
        fi
        if [[ $until =~ ^[0-9]{10}$ && $owner =~ ^[1-9][0-9]*$ ]] &&
           (( until > now && until <= now+90 )) && kill -0 "$owner" 2>/dev/null &&
           [[ $(readval phxfb_zc_faults) = 0 ]]; then last_zc=trial
        else
            sysctl -w debug.phxfb_zerocopy=0 || last_zc=unknown
        fi
    fi
    req=$(getctl vcn)
    if [[ $req != "$last_vcn" ]]; then
        case "$req" in
            full) rm -f "$LIB/phxva-off" "$LIB/phxva-no-enc" && last_vcn=$req ;;
            decode) touch "$LIB/phxva-no-enc" && rm -f "$LIB/phxva-off" && last_vcn=$req ;;
            off) touch "$LIB/phxva-off" && last_vcn=$req ;;
        esac
    fi
    want=0
    if [[ $(readval phxvcn) = 1 && $(readval phxmmvm) = 1 && ! -e "$G/vcnup/off" && ! -e "$G/av1-hw-off" && ! -e "$LIB/phxav1-off" && ! -e "$LIB/phxva-off" ]]; then want=1; fi
    current=$(readval phx_av1_cap)
    if [[ $current =~ ^[01]$ && $current != "$want" ]]; then sysctl -w "debug.phx_av1_cap=$want"; fi
    token=$(getctl repair)
    [[ $token =~ ^repair-(all|vcn|wifi)[[:space:]][0-9]{10}$ && $token != "$last_repair" ]] || return 0
    cmd=${token%% *}
    last_repair=$token
    : > "$ctl/repair"
    mapped="checked"
    case "$cmd" in
        repair-all|repair-vcn)
            if [[ -e "$LIB/phxva-off" || -e "$G/vcnup/off" ]]; then mapped=disabled
            elif [[ $(readval phxvcn) = 0 ]]; then
                touch "$G/repair-media"; mapped=queued
                launchctl kickstart system/local.vcnboot >/dev/null 2>&1 || mapped=unavailable
            elif [[ $want = 1 ]]; then sysctl -w debug.phx_hevc_boardid=1 debug.phx_av1_cap=1 || mapped=failed
            else mapped=limited; fi
            if [[ $cmd = repair-all ]]; then last=""; last_gpu=""; last_idle=""; last_boost=""; last_zc=""; surf_gpu_done=0; fi ;;
        repair-wifi)
            wifi=$(/usr/sbin/networksetup -listallhardwareports | awk '/Hardware Port: (Wi-Fi|AirPort)/{getline;print $2;exit}')
            if [[ $wifi =~ ^en[0-9]+$ ]] && /usr/sbin/networksetup -setairportpower "$wifi" on ; then last_awdl=""; mapped=up; else mapped=failed; fi ;;
    esac
    printf '%s %s %s\n' "$(date +%T)" "$cmd" "$mapped" > "$ctl/repair-status"
}

only_panel=0
case " $(sysctl -n kern.bootargs) " in *" phxfb2=0 "*) only_panel=1;; esac
since=0
surf_gpu_done=0; last_surf_gpu=""; last_irq_fence=""
last_hang_kills=""; last_flight_ts=0
FLIGHT_LOG=/var/log/xingyao-flight.log
CTL="$G/ctl"
ctl="$G/ctl"
last_policy=''; last_watch=0; last_recovery=0; stuck_count=0; state_before=''
apply_clpc(){
    local tier=$1 key i=0 values=() args=()
    case $tier in
        auto) values=(0 32 96 176 224 32 64 168 216 248 -1 1) ;;
        sprint) values=(0 16 80 160 224 16 48 144 208 248 -1 1) ;;
        eco) values=(0 32 112 176 224 32 96 192 224 248 -1 3) ;;
        *) return 1 ;;
    esac
    for key in epp_rt_ac epp_fg_ac epp_norm_ac epp_util_ac epp_bg_ac epp_rt_dc epp_fg_dc epp_norm_dc epp_util_dc epp_bg_dc idle_epp_dc bg_cap; do
        args+=("debug.phxs0ix_clpc_$key=${values[$i]}"); i=$((i+1))
    done
    sysctl -w debug.phxs0ix_clpc=1 >/dev/null &&
    sysctl -w debug.phxs0ix_clpc_idle_epp_ac=-1 debug.phxs0ix_clpc_use_task_qos=2 debug.phxs0ix_clpc_rt_cstate=1 "${args[@]}" >/dev/null &&
    [[ $(readval phxs0ix_clpc_idle_epp_ac) = -1 && $(readval phxs0ix_clpc_idle_epp_dc) = -1 ]]
}
race_policy(){
    quiet=1400; delay=30
    if [[ $src = *Battery* ]]; then quiet=1200; delay=10; fi
}
apply_race(){
    sysctl -w "debug.phx_pm_race_idle_cap=$quiet" debug.phx_pm_up=55 debug.phx_pm_race_burst_subs=40 debug.phx_pm_race_fast_ms=50 &&
    [[ $(sysctl -n debug.phx_pm_race_idle_cap debug.phx_pm_up debug.phx_pm_race_burst_subs debug.phx_pm_race_fast_ms) = "$quiet"$'\n55\n40\n50' ]]
}
watch_vcn(){
    local status
    if ((woke || now-last_watch>20)) || [[ -e $G/vcnup/off || $last_vcn = off || -e $LIB/phxva-off ]]; then
        stuck_count=0; last_watch=$now; return
    fi
    ((now-last_watch>=6)) || return
    last_watch=$now; status=$(readval phxvcn_stat)
    if [[ $status != 'vcn 1 stuck 1 '* ]]; then stuck_count=0; return; fi
    stuck_count=$((stuck_count+1))
    ((stuck_count>=2 && now-last_recovery>=120)) || return
    last_recovery=$now; stuck_count=0
    printf '%s stuck VCN %s\n' "$now" "$status" >> "$FLIGHT_LOG"
    if /bin/bash "$G/vcnup/recover_vcn.sh" >> "$FLIGHT_LOG" 2>&1; then
        echo "ok $now recovered-vcn" > "$ctl/repair-status"
    else echo "deferred-or-failed $now recover-vcn" > "$ctl/repair-status"; fi
}
getctl(){ local v=""; if [[ -f "$ctl/$1" && ! -L "$ctl/$1" ]]; then IFS= read -r -n 64 v < "$ctl/$1" || :; fi; printf '%s' "$v"; }

boot=$(sysctl -n kern.boottime | sed -En 's/.*sec = ([0-9]+),.*/\1/p')
while [[ ! -e "$G/cppc-off" && ! -e "$G/phxboot-off" ]]; do
    src=$(pmset -g batt | head -1)
    elapsed=-1
    if [[ $boot =~ ^[0-9]+$ ]]; then elapsed=$(( $(date +%s) - boot )); fi
    case "$src" in
        *"AC Power"*) epp=128 ;;
        *"Battery Power"*) epp=208; if ((elapsed>=0 && elapsed<60)); then epp=128; fi ;;
        *) pause_tick 15; continue ;;
    esac
    if ((elapsed>=60)) && pmset -g | grep -Eq '^[[:space:]]*lowpowermode[[:space:]]+1'; then epp=224; fi
    now=$(date +%s)
    woke=0
    cycle=$(readval phxs0ix_sleeps)
    if ((since>0 && now-since>12)) || [[ -n "$cycle" && $cycle != "${last_cycle:-$cycle}" ]]; then woke=1; last_zc=""; sleep 3; fi
    if ((woke)); then last_irq=""; last=""; last_idle=""; last_gpu=""; last_boost=""; last_awdl=""; fi
    if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending ]]; then
        cycle=$(readval phxs0ix_sleeps)
        if [[ $cycle =~ ^[0-9]+$ && ( $cycle != "${last_cycle:-}" || $woke = 1 ) ]]; then
            {
                date
                sysctl debug.phxs0ix_sleeps debug.phxs0ix_idle_stat debug.phxs0ix_cbase debug.phxs0ix_rsmu_auto debug.phxs0ix_ec_ready debug.phxs0ix_oshint debug.phxs0ix_s0i3_hints debug.phxs0ix_s0i3_status debug.phxs0ix_s0i3_last_us debug.phxs0ix_s0i3_total_us debug.phxs0ix_blockers debug.phx_wake_flags debug.phx_wake_stage
            } > "$G/xy-sleep.new" 2>&1
            mv -f "$G/xy-sleep.new" "$G/xy-sleep.txt"
            last_cycle=$cycle
        fi
    fi
    if ((elapsed>=100 && audit_done==0)) && [[ -f "$G/xy-devices.sh" ]]; then
        audit_done=1
        /bin/bash "$G/xy-devices.sh" &
    fi
    since=$now
    now_ts=$now
    if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending ]]; then
    # Called only after the existing GPU/VCN boot guards. Preserve an explicit opt-out.
    if [[ $(readval phxfb_drr) =~ ^[01]$ ]]; then
        drr=$(getctl drr); hz=$(getctl drr-hz)
        [[ -e $ctl/drr ]] || drr=1
        [[ -e $ctl/drr-hz ]] || hz=0
        if [[ $drr =~ ^[01]$ && $hz =~ ^(0|4[89]|[5-9][0-9]|1[01][0-9]|120)$ ]]; then
            if [[ $(readval phxfb_drr_hz) != "$hz" ]]; then sysctl -w "debug.phxfb_drr_hz=$hz" >/dev/null; fi
            if [[ $(readval phxfb_drr) != "$drr" ]]; then sysctl -w "debug.phxfb_drr=$drr" >/dev/null; fi
        fi
    fi
  # ---- 5b. WindowServer Host-Surface Sync (Fix Physical-Display Scroll/Hover Ghosting) ----
  # Upstream default debug.nvaccel_surface_gpu_on=1 lets WindowServer swap host-imported
  # IOSurface framebuffers asynchronously before RADV finishes compositing, causing
  # physical-display scroll/hover ghosting (while ScreenCaptureKit recordings look sharp).
  # Enforce =0 by default; override by touching /Users/Shared/gpu/surf-async-on or ctl/surf-sync=0.
  if sysctl -n debug.nvaccel_surface_gpu_on >/dev/null 2>&1; then
    want_surf_gpu=0
    if [[ -e "${G}/surf-async-on" ]]; then
      want_surf_gpu=1
    elif [[ -r "${CTL}/surf-sync" ]]; then
      ss_req=""
      read -r ss_req < "${CTL}/surf-sync" || true
      [[ "$ss_req" == "0" ]] && want_surf_gpu=1
    fi
    if [[ "$surf_gpu_done" -eq 0 || "$want_surf_gpu" != "$last_surf_gpu" || "$woke" -eq 1 ]]; then
      sysctl -w "debug.nvaccel_surface_gpu_on=${want_surf_gpu}" >/dev/null 2>&1 || true
      last_surf_gpu="$want_surf_gpu"
      surf_gpu_done=1
    fi
  fi

  # ---- 14. Zero-GFXOFF GPU Hang Flight Recorder ----
  # Captures CP/GRBM/PFP/ME/IH/VCN registers to persistent disk ONLY when kills increments
  # or a GFX/Compute ring accumulates >= 16 pending fences, so even a forced reboot retains
  # exact wedge diagnostics. debug.phx_hang_stat and debug.phx_ring_diag NEVER wake GFXOFF;
  # debug.phx_gcfault_stat is queried ONLY when gc_awake=1.
  if [[ "$woke" -eq 0 ]]; then
    fr_hang="$(sysctl -n debug.phx_hang_stat 2>/dev/null || true)"
    fr_ring="$(sysctl -n debug.phx_ring_diag 2>/dev/null || true)"
    if [[ -n "$fr_hang" ]]; then
      fr_kills="${fr_hang#kills=}"
      fr_kills="${fr_kills%% *}"
      [[ "$fr_kills" =~ ^[0-9]+$ ]] || fr_kills=0
      fr_gpend=0
      fr_cpend=0
      fr_awake=0
      if [[ "$fr_ring" == *"gfx("* ]]; then
        _tmp="${fr_ring#*gfx(}"
        _tmp="${_tmp#*)}"
        _gpart="${fr_ring#*gfx(}"
        _gpart="${_gpart%%)*}"
        if [[ "$_gpart" == *"pend="* ]]; then
          fr_gpend="${_gpart#*pend=}"
          fr_gpend="${fr_gpend%% *}"
          [[ "$fr_gpend" =~ ^[0-9]+$ ]] || fr_gpend=0
        fi
        if [[ "$fr_ring" == *"cmp("* ]]; then
          _cpart="${fr_ring#*cmp(}"
          _cpart="${_cpart%%)*}"
          if [[ "$_cpart" == *"pend="* ]]; then
            fr_cpend="${_cpart#*pend=}"
            fr_cpend="${fr_cpend%% *}"
            [[ "$fr_cpend" =~ ^[0-9]+$ ]] || fr_cpend=0
          fi
        fi
        [[ "$fr_ring" == *"gc_awake=1"* ]] && fr_awake=1
      fi
      fr_reason=""
      if [[ -n "$last_hang_kills" && "$fr_kills" -gt "$last_hang_kills" ]]; then
        fr_reason="kills:${last_hang_kills}->${fr_kills}"
      elif [[ ( "$fr_gpend" -ge 16 || "$fr_cpend" -ge 16 ) && $((now_ts - last_flight_ts)) -ge 10 ]]; then
        fr_reason="pend:gfx=${fr_gpend},cmp=${fr_cpend}"
      fi
      last_hang_kills="$fr_kills"
      if [[ -n "$fr_reason" ]]; then
        last_flight_ts="$now_ts"
        if [[ -f "$FLIGHT_LOG" ]]; then
          fr_sz="$(stat -f '%z' "$FLIGHT_LOG" 2>/dev/null || echo 0)"
          [[ "$fr_sz" -gt 262144 ]] && mv -f "$FLIGHT_LOG" "${FLIGHT_LOG}.1" 2>/dev/null || true
        fi
        fr_irq="$(sysctl -n debug.phx_irq_stat 2>/dev/null || true)"
        fr_vcn="$(sysctl -n debug.phxvcn_stat 2>/dev/null || true)"
        fr_fault="(skipped:gc_awake=0)"
        [[ "$fr_awake" -eq 1 ]] && fr_fault="$(sysctl -n debug.phx_gcfault_stat 2>/dev/null || true)"
        {
          printf '=== [%s] FLIGHT_RECORDER reason=%s src=%s ===\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$fr_reason" "$src"
          printf 'hang:  %s\n' "$fr_hang"
          printf 'ring:  %s\n' "$fr_ring"
          printf 'irq:   %s\n' "$fr_irq"
          printf 'vcn:   %s\n' "$fr_vcn"
          printf 'fault: %s\n' "$fr_fault"
        } >> "$FLIGHT_LOG" 2>/dev/null || true
        sync 2>/dev/null || true
      fi
    fi
  fi

    fi
    thermal=$(readval xy6_profile)
    profile=firmware
    if [[ $thermal =~ ^([0-9]+)[[:space:]][0-9]+[[:space:]][0-9]+[[:space:]][0-9]+[[:space:]][01]$ ]]; then
        case "${BASH_REMATCH[1]}" in
          1) profile=balanced ;;
          2) profile=performance
             if ((elapsed>=60 && epp!=224)); then
                 if [[ $src = *Battery* ]]; then epp=160; else epp=64; fi
             fi ;;
          3) profile=lid; if ((elapsed>=60)); then epp=224; fi ;;
        esac
    fi
    xy_profile=$(getctl xy101-profile)
    # Only adjust AC policy after startup. Do not override Fn performance, lid or low power.
    if ((elapsed>=90)) && [[ $src = *"AC Power"* && $epp = 128 && $profile != performance ]]; then
        case "$xy_profile" in
            balanced) epp=160 ;;
            cool) epp=192 ;;
        esac
    fi
    mode=$(getctl cppc-mode)
    case "$mode" in
        "epp "*) value=${mode#epp }; if [[ $value =~ ^[0-9]{1,3}$ ]] && ((10#$value<=255)); then epp=$((10#$value)); fi ;;
    esac
    # The HPT has no Wujie ERAX AC bit. Synchronize from pmset instead.
    dynamic=0; tc=0; healthy=0
    if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(readval phx_pm_state) = 1 && $(readval phx_hang_kills) = 0 && $(readval nvaccel_iop_ok) =~ ^[1-9][0-9]*$ ]]; then healthy=1; fi
    if [[ $(readval phxs0ix_clpc) =~ ^[12]$ ]]; then
        if [[ ! -e /var/db/phxboot.pending && ! -e /var/db/vcnboot.pending && $(readval phx_pm_state) = 1 ]]; then
            raw=$(readval phx_pm_soc_temp)
            tc=0
            if [[ $raw =~ ^[1-9][0-9]{2,4}$ ]] && ((raw<=12500)); then tc=$((raw/100)); fi
            if [[ $(readval phxs0ix_clpc_therm_c) =~ ^[0-9]+$ && ${last_tc:-} != "$tc" ]]; then
                sysctl -w "debug.phxs0ix_clpc_therm_c=$tc" >/dev/null && last_tc=$tc
            fi
        fi
        ac=0
        [[ $src = *"AC Power"* ]] && ac=1
        want=1
        tier=$(getctl clpc)
        [[ -e $ctl/clpc || -e $ctl/r15-static ]] || tier=auto
        [[ ! -e $ctl/r15-static ]] || tier=off
        if [[ $healthy = 1 && $tier =~ ^(auto|sprint|eco)$ && $mode != epp\ * && $epp != 224 && $profile != lid && $tc -gt 0 ]]; then
            if [[ $tier = "$last_policy" && $woke = 0 ]] || apply_clpc "$tier"; then
                last_policy=$tier; want=2
            else last_policy=''; fi
        else last_policy=''; fi
        hold=3500
        [[ $ac = 1 ]] && hold=1500
        current_hold=$(readval phxs0ix_clpc_down_hold_us)
        if [[ $current_hold =~ ^[0-9]+$ && $current_hold != "$hold" ]]; then
            sysctl -w "debug.phxs0ix_clpc_down_hold_us=$hold" >/dev/null || want=1
        fi
        if [[ $(readval phxs0ix_clpc_ac) != "$ac" ]]; then
            sysctl -w "debug.phxs0ix_clpc_ac=$ac" >/dev/null || want=1
        fi
        if [[ $(readval phxs0ix_clpc) != "$want" ]]; then
            sysctl -w "debug.phxs0ix_clpc=$want" >/dev/null || echo 'CLPC mode change rejected'
        fi
        if [[ $(readval phxs0ix_clpc) = 2 ]]; then dynamic=1; last=dynamic; fi
        choose=1
        if [[ $dynamic = 1 && ( ! -e $ctl/choose-cpu || $(getctl choose-cpu) = auto ) ]]; then choose=2; fi
        if [[ $(readval phxs0ix_choose_cpu) =~ ^[12]$ && $(readval phxs0ix_choose_cpu) != "$choose" ]]; then
            sysctl -w "debug.phxs0ix_choose_cpu=$choose" >/dev/null || echo 'choose mode rejected'
        fi
    fi
    if [[ $dynamic = 0 && $last != "$epp" ]]; then
        sysctl -w debug.phx_cppc_enable=1 >/dev/null &&
        sysctl -w debug.phx_cppc_max=-2 debug.phx_cppc_min=-2 "debug.phx_cppc_epp=$epp" >/dev/null &&
        sysctl -w debug.phx_cppc_apply=1 >/dev/null &&
        verify_policy "$epp" || { echo "CPPC apply/readback failed, no retry"; exit 1; }
        echo "$(date) verified 16 threads EPP=$epp"
        last=$epp
    fi
    boost=$(getctl cppc-boost)
    if [[ $boost =~ ^[01]$ && $boost != "$last_boost" ]]; then
        sysctl -w "debug.phx_cppc_boost=$boost" && last_boost=$boost
    fi
    awdl=$(getctl awdl)
    case "$(getctl xy101-wifi)" in
        speed) link=down ;;
        sharing) link=up ;;
        *) case "$awdl" in
          on) link=up ;;
          off) link=down ;;
          *) if [[ $src = *Battery* || $xy_profile != original ]]; then link=down; else link=up; fi ;;
        esac ;;
    esac
    if [[ $link != "$last_awdl" || $woke = 1 || $((now/30)) != "$awdl_check" ]]; then
        awdl_check=$((now/30))
        flags=$(ifconfig awdl0 2>/dev/null | head -1)
        actual=down
        if [[ $flags = *"<UP,"* || $flags = *",UP,"* ]]; then actual=up; fi
        last_awdl=missing
        if [[ -n $flags ]]; then
            if [[ $actual = "$link" ]] || ifconfig awdl0 "$link" 2>/dev/null; then last_awdl=$link; else last_awdl=failed; fi
        fi
    fi
    if ((elapsed>=90)) && [[ ! -e /var/db/phxboot.pending ]]; then
        if [[ $(readval phxs0ix_ready) = 1 && $(readval phxs0ix_cbase) = 1043 && $(readval phxs0ix_rsmu_auto) = 0 && ( $(readval phxs0ix_oshint) = 0 || " $(sysctl -n kern.bootargs) " = *" -xys0ix "* ) ]]; then
            idle=0
            if [[ $src = *Battery* && ( $(getctl idle-cstate) = auto || ! -e "$ctl/idle-cstate" ) ]]; then idle=3; fi
            case "$(getctl idle-cstate)" in 0) idle=0;; 1) idle=1;; 2) idle=2;; 3) idle=3;; esac
            if [[ $idle != "$last_idle" || $(readval phxs0ix_idle_cstate) != "$idle" ]]; then
                sysctl -w "debug.phxs0ix_idle_cstate=$idle" && last_idle=$idle
            fi
        fi
    fi
    if [[ $healthy = 1 ]]; then
        gate_and_media
        watch_vcn
        cap=$(getctl gpu-cap)
        if [[ $cap = auto && $xy_profile != cool && ! -e $ctl/r15-static ]]; then cap=race; fi
        if [[ $cap = race && -e $ctl/r15-static ]]; then cap=auto; fi
        if [[ $cap = race && ( $epp = 224 || $profile = lid ) ]]; then cap=eco; fi
        if [[ $cap = race && ! $(readval phx_pm_race_idle_cap) =~ ^[0-9]+$ ]]; then cap=auto; fi
        if [[ $xy_profile = cool && ( -z $cap || $cap = auto ) && $profile != performance ]]; then cap=eco; fi
        case "$cap" in
            race) mhz=0; policy=3; race_policy ;;
            eco) mhz=1200; policy=2; delay=60 ;;
            silent) mhz=800; policy=1; delay=50 ;;
            max) mhz=2700; policy=0; delay=100 ;;
            *) hw=0
               if [[ $only_panel != 1 ]]; then hw=$(readval phxfb1_hw); fi
               if [[ $src = *Battery* && ( $profile != performance || $epp = 224 ) && $hw =~ ^[0-9]+$ ]] && (( (hw & 3)==0 )); then
                   mhz=1200; policy=2; delay=60
               else mhz=0; policy=0; delay=100; fi ;;
        esac
        # Shorter gating window only on battery with low GPU load. Keep GPU caps unchanged.
        if [[ $src = *Battery* && $policy != 0 && $policy != 3 && $(getctl gfxoff) = 1 ]]; then
            busy=$(readval phx_pm_busy)
            if [[ $busy =~ ^[0-9]+$ ]] && (( busy <= 3 )); then delay=40; fi
        fi
        if [[ "$policy:$mhz:$delay" != "$last_gpu" || $(readval phx_pm_mode) != "$policy" ]]; then
            if [[ $policy = 3 ]] && ! apply_race; then
                policy=2; mhz=1200; delay=60
            fi
            if [[ $policy != 3 && $(readval phx_pm_up) = 55 ]]; then sysctl -w debug.phx_pm_up=70; fi
            sysctl -w "debug.phx_pm_gfx_max=$mhz" "debug.phx_pm_gfxoff_delay_ms=$delay" "debug.phx_pm_mode=$policy" && last_gpu="$policy:$mhz:$delay"
        fi
    fi
    {
        sysctl debug.phxs0ix_idle_cstate debug.phxs0ix_idle_stat debug.phxs0ix_s0i3_last_us 2>/dev/null || :
        echo "Fn=$profile XYTS_raw=$thermal"
        echo "IdleRequest=$last_idle AWDL=$last_awdl GPU-cap:delay=$last_gpu Boost=${last_boost:-firmware}"
        echo "$(date) CPPC EPP=$last"
        if [[ $(readval phx_pm_state) = 1 ]]; then
            sysctl debug.phx_pm_gfx_temp debug.phx_pm_soc_temp debug.phx_pm_throttler debug.phx_pm_apu_mw debug.phx_pm_updates debug.phx_pm_gfxoff_state debug.phx_pm_gfx_allows
        else
            echo "SMU sensor data unavailable"
        fi
    } > "$G/xy-power.new"
    mv -f "$G/xy-power.new" "$G/xy-power.txt"
    state="epp=$last profile=$profile boost=$last_boost gpu=$last_gpu vcn=$last_vcn zc=$last_zc awdl=$last_awdl idle=$last_idle"
    if [[ $state != "$state_before" ]]; then
        printf '%s\n' "$state" > "$G/daemon-state.new" && mv -f "$G/daemon-state.new" "$G/daemon-state" && state_before=$state
    fi
    # Keep the original cadence while starting and during the optional test.
    if ((elapsed>=120)) && [[ $last_zc = 0 && $xy_profile != original ]]; then pause_tick 8; else pause_tick 5; fi
done

