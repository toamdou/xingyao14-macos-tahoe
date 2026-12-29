#!/bin/bash
set -euo pipefail
# Paths must be absolute. Only stage the three EFI bundles, no live writes.
cd "$(dirname "$0")"
sdk=${1:?MacKernelSDK}; upstream=${2:?Wujie checkout}; usb=${3:?OpenUSB4 checkout}; table=${4:?FACP1.aml}
base="$upstream/scripts/macos/build-out/phxs0ix/PhxBringup.kext"
[[ $(shasum -a 256 "$base/Contents/MacOS/PhxBringup" | cut -d' ' -f1) = e3fe7f8e5e6839f7c043eb5e8f832ba5baec858326bc2b92ee70fc65a5b63cc3 ]]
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
mkdir -p payload
ditto S0ix/build/PhxS0ix.kext payload/XY74Idle.kext
ditto "$base" payload/XY74Bringup.kext
ditto "$usb/build/PhoenixLab/OpenUSB4.kext" payload/OpenUSB4.kext
for k in payload/*.kext; do codesign --verify --strict "$k"; plutil -lint "$k/Contents/Info.plist"; done
shasum -a 256 payload/*.kext/Contents/MacOS/*
