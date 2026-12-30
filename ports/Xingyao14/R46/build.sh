set -eu
export TMPDIR=$PWD/R46/tmp CLANG_MODULE_CACHE_PATH=$PWD/R46/tmp/modules
cd XingyaoControlCenter
swift build -c release --disable-sandbox --cache-path "$TMPDIR/cache" --config-path "$TMPDIR/config" --security-path "$TMPDIR/security" > ../R46/build.log 2>&1 || { grep -A3 'error:' ../R46/build.log | head -16;exit 1; }
