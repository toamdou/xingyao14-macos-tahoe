#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
b=/var/root/Xingyao-R21
val(){ sysctl -n debug.phxs0ix_"$1"; }
[[ $(id -u) == 0 && -d $b && $(val gpio_pin) == 0 && $(val gpio_wake) == 1 ]]
if [[ ${1:-} == undo ]];then
 [[ $(val gpio_pin2) == 8 && $(cat "$b/gpio.session") == "$(sysctl -n kern.bootsessionuuid)" ]]
 sysctl -w debug.phxs0ix_gpio_pin2=-1
 exit
fi
[[ $(val gpio_pin2) == -1 && $(val ready) == 1 && $(val gpe_mask) == 2048 ]]
kmutil showloaded 2>/dev/null | grep -q 7E490B0E-4D6C-35C9-9A13-DA950F0022E4
node=$(ioreg -r -n TPDD -l -w0 -d1)
[[ $node == *'"gpioIRQ" = 8'* && $node == *'"gpioPin" = 8'* && $node == *'"i2cAddress" = 44'* && $node == *'"IOName" = "BLTP7853"'* ]]
sysctl -n kern.bootsessionuuid > "$b/gpio.session"
sysctl debug.phxs0ix_gpio_pin debug.phxs0ix_gpio_pin2 debug.phxs0ix_gpio_wake debug.phxs0ix_gpio_diag debug.phxs0ix_stat > "$b/gpio-before-$(date +%s)"
sysctl -w debug.phxs0ix_gpio_pin2=8
[[ $(val gpio_pin2) == 8 && $(val gpio_pin) == 0 ]] || { sysctl -w debug.phxs0ix_gpio_pin2=-1;exit 1; }
