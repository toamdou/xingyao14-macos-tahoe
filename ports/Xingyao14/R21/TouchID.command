#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ! -t 0 || ! -t 1 || -n ${SSH_CONNECTION:-} ]];then echo '请在本机终端运行。';exit 1;fi
printf '%s\n' '本机 Touch ID 授权，使用 macOS sudo，取消可按 Control-C。' '1 检查指纹服务连接' '2 只读核对 EFI 和驱动' '3 恢复 R20 电源与控制中心' '4 撤销 R21 的指纹与睡眠调整' '0 退出'
read -rp '操作编号 ' selection
case $selection in
 1) args=(/usr/local/bin/ntidctl status);;
 2) args=(/usr/bin/python3 -IB "$PWD/../R20/efi.py");;
 3) args=(/usr/bin/python3 -IB "$PWD/../R20/recover.py");;
 4) args=(/usr/bin/python3 -IB "$PWD/apply.py" undo);;
 *) exit 0;;
esac
/usr/bin/sudo -k -- "${args[@]}"
if [[ $selection == 3 ]];then
 /usr/bin/pkill -u "$(id -u)" -x XingyaoControlCenter || true
 open /Applications/XingyaoControlCenter.app
fi
