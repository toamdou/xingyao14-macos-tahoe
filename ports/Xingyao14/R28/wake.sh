set -eu
export TMPDIR=$PWD/tmp
clang -fblocks -O2 -DXY_PANEL_RESUME -Wall src/xywake.c -framework IOKit -framework CoreFoundation -o payload/xywake
codesign -fs - payload/xywake
codesign --verify --strict payload/xywake
