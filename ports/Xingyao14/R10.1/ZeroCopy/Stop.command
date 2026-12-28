#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ $(uname -s) = Darwin ]] || exit 1
sudo touch /var/run/xy101.stop
sudo sysctl -w debug.phxfb_zerocopy=0
[[ $(sysctl -n debug.phxfb_zerocopy) = 0 ]] || exit 1
echo '已确认关闭。'
