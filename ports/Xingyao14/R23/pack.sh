set -eu
export TMPDIR=$PWD/R23/tmp
bash R23/build.sh
a=R23/XingyaoControlCenter.app
[[ -d $a ]] || cp -R R20/package/XingyaoControlCenter.app "$a"
install -m755 XingyaoControlCenter/.build/release/XingyaoControlCenter "$a/Contents/MacOS/XingyaoControlCenter"
plutil -replace CFBundleShortVersionString -string 23.0 "$a/Contents/Info.plist"
plutil -replace CFBundleVersion -string 23 "$a/Contents/Info.plist"
codesign -fs - "$a"
codesign --verify --strict "$a"
dwarfdump --uuid "$a/Contents/MacOS/XingyaoControlCenter"
