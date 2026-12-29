#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
up=${1:?Provide the Wujie 8c8753e checkout}
[[ $(git -C "$up" rev-parse HEAD) = 8c8753e4ad2c1f861e322485446452e81cc38b97 ]]
mkdir -p payload
cp ../R13/update.py payload/base.py
cp ../R14/esp.id esp.id
ditto "$up/scripts/macos/build-out/native-metal/NVMTLDriver.bundle" payload/NVMTLDriver.bundle
clang -arch x86_64 -Wall -Werror -fblocks xywake.c -framework CoreFoundation -framework IOKit -o payload/xywake
codesign -fs - payload/xywake
codesign --verify --strict payload/xywake
codesign --verify --strict payload/NVMTLDriver.bundle
for f in *.sh *.command; do bash -n "$f"; done
shasum -a 256 *.sh *.command install.py esp.id payload/{base.py,xywake} payload/NVMTLDriver.bundle/Contents/{Info.plist,_CodeSignature/CodeResources,MacOS/NVMTLDriver} > SHA256SUMS
