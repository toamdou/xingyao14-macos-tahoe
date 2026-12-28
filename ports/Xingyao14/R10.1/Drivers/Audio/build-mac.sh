#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
[[ $# = 3 && $3 = /* && $2 = /* && ! -e $3 ]] || { echo 'build-mac.sh tranc /absolute/MacKernelSDK /absolute/newdir'; exit 1; }
python3 "$here/adapt.py" "$1" "$3"
cd "$3"
mkdir -p "$3/Overlay/IOKit/audio"
cp "$3"/IOAudioFamily/*.h "$3/Overlay/IOKit/audio/"
xcodebuild -project VoodooHDA_BL.xcodeproj -target VoodooHDA -configuration Release ARCHS=x86_64 CODE_SIGNING_ALLOWED=NO GCC_FAST_MATH=NO CURRENT_PROJECT_VERSION=3.7.2 HEADER_SEARCH_PATHS="$3/Overlay $2/Headers" LIBRARY_SEARCH_PATHS="$2/Library/universal" CONFIGURATION_BUILD_DIR="$3/out" build

