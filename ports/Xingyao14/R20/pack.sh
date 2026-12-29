set -eu
export TMPDIR=$PWD/R20/tmp
p=R20/package
a=$p/XingyaoControlCenter.app
if [[ ! -d $a ]]; then cp -R R20/before.app "$a";fi
install -m755 XingyaoControlCenter/.build/release/XingyaoControlCenter "$a/Contents/MacOS/XingyaoControlCenter"
plutil -replace CFBundleShortVersionString -string 20.0 "$a/Contents/Info.plist"
plutil -replace CFBundleVersion -string 20 "$a/Contents/Info.plist"
codesign -fs - "$a"
cd "$p"
chmod 755 *.command power.sh
find XingyaoControlCenter.app -type f -exec shasum -a 256 {} + > SHA256SUMS
shasum -a 256 *.py *.sh *.command >> SHA256SUMS
bash Manage.command check
