set -eu
export TMPDIR=$PWD/R20/tmp CLANG_MODULE_CACHE_PATH=$PWD/R20/tmp/modules
cd XingyaoControlCenter
swift build -c release --disable-sandbox --cache-path "$TMPDIR/cache" --config-path "$TMPDIR/config" --security-path "$TMPDIR/security" > ../R20/build.log 2>&1 || { grep -A3 'error:' ../R20/build.log | head -16;exit 1; }
