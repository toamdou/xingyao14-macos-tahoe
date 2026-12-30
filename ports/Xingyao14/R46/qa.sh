set -eu
bash R46/build.sh
cd R46
bash pack.sh
export TMPDIR=$PWD/tmp
XY_SNAPSHOT_DIR=$PWD/tmp/qa ./XingyaoControlCenter.app/Contents/MacOS/XingyaoControlCenter >tmp/qa.log 2>&1
shasum tmp/qa/*.png | cut -c1-40 | sort -u | wc -l
