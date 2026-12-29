set -eu
export TMPDIR=$PWD/资料/核查/tmp
u=Wujie/scripts/macmini
d=R16/src/phxaccel
cp "$u"/phxaccel-harness/* "$d/"
cp "$u"/phx_{gamma,drr,zc_sync}_policy.h "$u"/phxscale_tables_wujie14.h "$d/"
cp "$u"/nvrm_accel_wujie14.cpp "$d/accel/nvrm-accel.cpp"
cp "$u"/phxagdc_wujie14.cpp "$d/accel/phxagdc.cpp"
cp R16/display/phxfb.cpp "$d/accel/phxfb.cpp"
bash "$d/build.sh" "$PWD/MacKernelSDK"
