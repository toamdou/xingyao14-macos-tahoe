policy(){
 local mode=board sleepmode=deep hint=1
 if [[ -f $G/ctl/r20-sleep && ! -L $G/ctl/r20-sleep ]];then read -r mode < "$G/ctl/r20-sleep" || mode=safe;fi
 if [[ -f $G/ctl/sleep-mode && ! -L $G/ctl/sleep-mode ]];then read -r sleepmode < "$G/ctl/sleep-mode" || sleepmode=shallow;fi
 case $mode in
  board) dcn=3; vcn=0; d3=64;;
  media) dcn=3; vcn=0; d3=0;;
  *) dcn=0; vcn=0; d3=0;;
 esac
 if [[ $sleepmode != deep ]];then hint=0;d3=0;dcn=0;fi
 if [[ $mode:$sleepmode != "$lastmode" ]];then
  ready || exit 1
  setval phxs0ix_d3hot 0
  setval phx_pm_dcn_s0i3 0
  setval phx_pm_vcn_s0i3 0
  setval phxs0ix_oshint "$hint"
  setval phx_pm_dcn_s0i3 "$dcn"
  setval phxs0ix_d3hot "$d3"
  lastmode=$mode:$sleepmode
 fi
}
