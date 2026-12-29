set -eu
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp CLANG_MODULE_CACHE_PATH=$PWD/tmp/modules
u=../R27/Wujie/native-metal
health(){ [[ $(sysctl -n debug.phx_hang_kills) == 0 && $(sysctl -n debug.nvaccel_iop_fail) == 0 && $(sysctl -n debug.phxfb_zc_faults) == 0 && $(sysctl -n debug.phx_pm_state) == 1 ]]; }
for f in "$u"/tests/test_m{12f,15a,15b,16}_*.mm;do
 name=${f##*/};bin=tmp/${name%.mm}
 clang++ -O2 -std=c++20 -fobjc-arc -arch x86_64 -mmacosx-version-min=15.0 -I"$u/include" "$f" -framework Metal -framework MetalFX -framework IOKit -framework Foundation -framework IOSurface -framework QuartzCore -framework CoreImage -framework CoreVideo -framework CoreGraphics -framework AppKit -framework CoreText -framework MetalPerformanceShaders -framework Vision -o "$bin" >"$bin.build" 2>&1 || { head -10 "$bin.build"; exit 1; }
 health
 args=(--bundle "$PWD/payload/NVMTLDriver.bundle")
 case $name in test_m12f*) args=("$PWD/payload/NVMTLDriver.bundle");; test_m15b*) args+=(--quick);; esac
 "$bin" "${args[@]}" > "$bin.log" 2>&1 || { tail -10 "$bin.log";exit 1; }
 tail -3 "$bin.log";health
done
