set -eu
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp CLANG_MODULE_CACHE_PATH=$PWD/tmp/modules
u=../R27/Wujie/native-metal
for f in "$u"/tests/test_v{67,68,69,70,71,72,73,74,75,76,77,78,79}_*.mm; do
 name=${f##*/}
 clang++ -O2 -std=c++20 -fobjc-arc -arch x86_64 -mmacosx-version-min=15.0 -I"$u/include" "$f" -framework Metal -framework MetalFX -framework IOKit -framework Foundation -framework IOSurface -framework QuartzCore -framework CoreImage -framework CoreVideo -framework CoreGraphics -framework AppKit -o tests/${name%.mm} >tmp/$name.log 2>&1 || { head -10 tmp/$name.log; exit 1; }
done
