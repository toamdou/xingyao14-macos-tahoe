#!/bin/bash
# Run in the P916F workspace. No device calls, install, reboot or persistent changes.
set -euo pipefail
umask 077
X=$PWD/Xingyao/ports/Xingyao14
W=$PWD/Wujie
U=$W/scripts/macmini
B=$PWD/私有备份
[[ $(git -C "$W" rev-parse HEAD) == 190221c091b377fd38fe717d44ea03d75092db34 ]]
t=$(mktemp -d "$PWD/资料/核查/.offline.XXXXXXXX")
trap 'rm -rf -- "$t"' EXIT
export TMPDIR=$t CLANG_MODULE_CACHE_PATH=$t/modules PYTHONDONTWRITEBYTECODE=1 COPYFILE_DISABLE=1
bash "$B/核对启动链.sh"
python3 -B "$X/R15/Agent/guards.py"
tar -xzf "$B/R15回退链.tar.gz" -C "$t"
cmp "$X/R13/update.py" "$t/Xingyao-R15/payload/base.py"
cp "$X/R15/test.py" "$t/Xingyao-R15/"
mv "$t/Xingyao-R14" "$t/R14"
(cd "$t/Xingyao-R15" && python3 -B test.py)
(cd "$X/R15" && bash test.sh)
clang -Wall -Werror "$X/R15/Wake/test.c" -o "$t/wake"
"$t/wake"
for f in "$U"/test_phx*unit.cpp "$U"/phxs0ix/test_phxclpc_policy_unit.c "$U"/phxva/test_vcn_dpb_bounds_unit.c "$W"/native-metal/tests/test_phx_{mem,io,waitq}_policy_unit.cpp; do
 case $f in *.cpp) cc='clang++ -std=c++17';; *) cc='clang -std=c11';; esac
 $cc -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -I "$W/native-metal/include" "$f" -o "$t/unit"
 "$t/unit" > "$t/unit.log"
 echo "PASS ${f##*/}"
done
for name in PhxS0ix.cpp phx_clpc_policy.h Info.plist test_phxclpc_policy_unit.c; do
 git -C "$W" show "d20ee21:scripts/macmini/phxs0ix/$name" > "$t/base"
 git merge-file -p "$X/R14/S0ix/$name" "$t/base" "$U/phxs0ix/$name" > "$t/$name"
done
plutil -lint "$t/Info.plist"
grep -q 'p916fFadt' "$t/PhxS0ix.cpp"
grep -q 'gRsmuAuto *= 0;' "$t/PhxS0ix.cpp"
grep -q 'gChooseBgSmt' "$t/PhxS0ix.cpp"
cp "$X/R14/S0ix/"{test_h255.cpp,test_board.cpp,P916F.h} "$t/"
clang -std=c11 -fsanitize=address,undefined "$t/test_phxclpc_policy_unit.c" -o "$t/policy"
"$t/policy"
for f in test_board test_h255; do
 clang++ -std=c++17 -fsanitize=address,undefined "$t/$f.cpp" -o "$t/$f"
 "$t/$f" "$B/硬件/FACP1.aml"
 echo "PASS $f"
done
clang++ -std=c++17 -fsanitize=address,undefined -I"$U" "$X/R15/Agent/SDC4203.cpp" -o "$t/panel"
"$t/panel"
make -C "$W/native-metal" BUILD_DIR="$t/metal" test-m16 test-v65 test-v66 test-v67 > "$t/metal.log"
echo 'PASS offline. GPU tests compiled only. No candidate kernel built or installed.'
