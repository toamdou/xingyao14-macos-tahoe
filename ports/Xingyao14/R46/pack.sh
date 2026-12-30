set -eu
a=$PWD/XingyaoControlCenter.app
if [[ ! -d "$a" ]];then
 mkdir -p "$a/Contents/"{MacOS,Resources}
 cp /Applications/XingyaoControlCenter.app/Contents/Info.plist "$a/Contents/"
 cp /Applications/XingyaoControlCenter.app/Contents/Resources/{AppIcon.icns,SDC4203-EDID.icc} "$a/Contents/Resources/"
 plutil -replace CFBundleVersion -string 46 "$a/Contents/Info.plist"
 plutil -replace CFBundleShortVersionString -string 46.0 "$a/Contents/Info.plist"
 plutil -replace LSMinimumSystemVersion -string 14.2 "$a/Contents/Info.plist"
fi
install -m755 ../XingyaoControlCenter/.build/release/XingyaoControlCenter "$a/Contents/MacOS/"
codesign -fs - "$a"
codesign --verify --strict "$a"
dwarfdump --uuid "$a/Contents/MacOS/XingyaoControlCenter"
