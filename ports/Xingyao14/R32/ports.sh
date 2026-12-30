# Validated separately for each physical output. The secondary heads share DMUB.
verified(){
    local file=$D/xy-$1-verified
    [[ -f $file && ! -L $file && $(stat -f %u "$file") == 0 ]] || return 1
    [[ $(stat -f %Lp "$file") =~ ^(400|440|444|600|640|644)$ ]]
}
case ${1:-} in
    '') port=hdmi ;;
    dp) port=dp; [[ $args == *' phxfb3=1 '* ]] || exit 0 ;;
    dp2) port=dp2; [[ $args == *' phxfb3=1 '* && $args == *' phxfb4=1 '* ]] || exit 0 ;;
    *) exit 1 ;;
esac
verified "$port" || exit 0
