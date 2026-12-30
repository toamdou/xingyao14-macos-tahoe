set -eu
export TMPDIR=$PWD/tmp
k=payload/XingyaoPowerButton.kext
mkdir -p "$k/Contents/MacOS"
cp src/button/Info.plist "$k/Contents/"
clang++ -arch x86_64 -mmacosx-version-min=11.0 -mkernel -fno-builtin -fno-common -nostdinc -I../MacKernelSDK/Headers -DKERNEL -DKERNEL_PRIVATE -DDRIVER_PRIVATE -DAPPLE -DNeXT -Os -Wall -std=c++17 -fapple-kext -fno-rtti -fno-exceptions -c src/button/XingyaoPowerButton.cpp -o tmp/button.o
clang++ -arch x86_64 -mmacosx-version-min=11.0 -nostdlib -Xlinker -kext -L../MacKernelSDK/Library/x86_64 -lkmod -lcc_kext tmp/button.o -o "$k/Contents/MacOS/XingyaoPowerButton"
codesign -fs - "$k"
codesign --verify --strict "$k"
dwarfdump --uuid "$k/Contents/MacOS/XingyaoPowerButton"
