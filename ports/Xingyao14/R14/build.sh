#!/bin/bash
set -euo pipefail
# Stage only. The last argument is the stock Xingyao XY74Panel.kext.
cd "$(dirname "$0")"
sdk=${1:?MacKernelSDK}; upstream=${2:?Wujie checkout}; usb=${3:?OpenUSB4 checkout}; table=${4:?FACP1.aml}
base="$upstream/scripts/macos/build-out/phxs0ix/PhxBringup.kext"
[[ $(git -C "$upstream" rev-parse HEAD) = d20ee21b058b013347272bbdc51ecb50bfa772d3 ]]
[[ $(shasum -a 256 "$base/Contents/MacOS/PhxBringup" | cut -d' ' -f1) = 0ada2d6db66ea223ded65fe839d24731d7edfb44808428717e4e3ad62e3f35ee ]]
b=$upstream/scripts/macos/build-out
panel=${5:?XY74Panel.kext}
bash -n hdmid.sh
bash -n phxboot.sh
bash -n phxcppcd.sh
bash -n bringup5.sh
bash S0ix/build.sh "$sdk"
clang++ -std=c++17 S0ix/test_board.cpp -o S0ix/build/board
S0ix/build/board "$table"
clang++ -std=c++17 S0ix/test_h255.cpp -o S0ix/build/h255
S0ix/build/h255
clang S0ix/test_phxclpc_policy_unit.c -o S0ix/build/policy
S0ix/build/policy
make -C "$usb" test-amd amd-lab
codesign -s - S0ix/build/PhxS0ix.kext
mkdir payload
clang -arch x86_64 -Wall -Werror -fblocks xywake.c -framework CoreFoundation -framework IOKit -o payload/xywake
codesign -s - payload/xywake
cp ../R13/update.py payload/base.py
ditto "$panel" payload/XY74Panel.kext
python3 - <<'PY'
import pathlib,hashlib
p=pathlib.Path('payload/XY74Panel.kext/Contents/MacOS/XingyaoPanelBridge')
b=p.read_bytes()
if hashlib.sha256(b).hexdigest()!='da7f3ddaf84ae9e1452bf7cad83887b6931eee73ad4e747a67f66390e3b0a8eb': raise ValueError('PanelBridge mismatch')
old=bytes.fromhex('f4b031b3e1ea3c0fb1e567697758697d')
if b.count(old)!=1: raise ValueError('PanelBridge UUID check mismatch')
p.write_bytes(b.replace(old,bytes.fromhex('73baa08d0f713459a46a0599919b7e42')))
PY
codesign -fs - payload/XY74Panel.kext
ditto "$b/ext-display/PhxAccel.kext" payload/PhxAccel.kext
exe=PhxAccel.kext/Contents/MacOS/PhxAccel
python3 port14.py "$b/ext-display/$exe" payload/patched
mv payload/patched "payload/$exe"
chmod 755 "payload/$exe"
codesign -fs - payload/PhxAccel.kext
for item in "$b/native-metal/NVMTLDriver.bundle" "$b/phxva/"*.bundle; do
    ditto "$item" "payload/${item##*/}"
    codesign --verify --strict "payload/${item##*/}"
done
mkdir payload/hdmi
cp "$upstream"/scripts/macos/ext-display/{dp-on.sh,dp-off.sh,plan_dp*.txt,plan_fmt8_*.txt} payload/hdmi/
ditto S0ix/build/PhxS0ix.kext payload/XY74Idle.kext
ditto "$base" payload/XY74Bringup.kext
ditto "$usb/build/PhoenixLab/OpenUSB4.kext" payload/OpenUSB4.kext
for k in payload/*.kext; do codesign --verify --strict "$k"; plutil -lint "$k/Contents/Info.plist"; done
shasum -a 256 payload/*.kext/Contents/MacOS/*
