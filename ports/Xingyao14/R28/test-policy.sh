set -eu
source policy.sh
for test in '2 2 Battery auto auto:1 108 180 152 400' '2 2 Battery eco auto:2 84 168 145 400' '2 2 AC auto 2:0 0 0 0 1500' '1 2 Battery auto 2:0 0 0 0 1500' '2 1 Battery auto 2:0 0 0 0 1500' '2 2 Battery sprint auto:0 0 0 0 400' '2 2 Battery auto 2:2 108 180 152 400' '2 2 Battery auto 0:0 0 180 152 400' '2 2 Battery auto 2-eco:2 84 180 152 400'; do
 set -- ${test%:*}; [[ $(xy_policy "$1" "$2" "$3 Power" "$4" "$5") == "${test#*:}" ]] || exit 1
done
echo PASS
