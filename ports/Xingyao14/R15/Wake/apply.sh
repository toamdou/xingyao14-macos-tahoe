#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
cd "$(dirname "$0")"
old=6be2acf0c51b951e41e40996bb774374a1e8651541518bac24e59ed3c6f8902a
new=cdbbfbf1180e894d8491dbb8a476afb062d75c65e2e04b28acb422afd9072bf5
dst=/Users/Shared/gpu/xywake
back=/var/root/Xingyao-R15/resume-display
job=system/local.xingyao.xywake
check(){ echo "$1  $2" | shasum -a 256 -c -; }
swap(){
    local tmp
    tmp=$(mktemp -d /Users/Shared/gpu/.wake.XXXXXXXX)
    install -o root -g wheel -m 755 "$1" "$tmp/xywake"
    check "$2" "$tmp/xywake"
    codesign --verify --strict "$tmp/xywake"
    mv -f "$tmp/xywake" "$dst"
    rmdir "$tmp"
    launchctl kickstart -k "$job"
    sleep 2
    launchctl print "$job" | grep 'state = running'
    check "$2" "$dst"
}
[[ $EUID == 0 && ! -L $dst && ! -L ${dst%/*} && $(stat -f '%u:%Lp' "${dst%/*}") == 0:755 ]]
if [[ ${1:-} == undo ]]; then
    check "$new" "$dst"
    check "$old" "$back/xywake"
    swap "$back/xywake" "$old"
    exit
fi
[[ ${1:-} == install && ! -e $back && ! -e /var/db/phxboot.pending ]]
check "$old" "$dst"
check "$new" xywake
check 420b4e5f628b478002fb2604fb03676d8972c6d3967babbc9d39e58c020a2147 /Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel
kmutil showloaded 2>/dev/null | grep -i 'com.luuumi.PhxAccel .*73BAA08D-0F71-3459-A46A-0599919B7E42'
launchctl print "$job" | grep 'state = running'
mkdir -m 700 "$back"
cp -p "$dst" "$back/xywake"
cp apply.sh "$back/"
check "$old" "$back/xywake"
trap 'if [[ $? != 0 ]] && ! cmp -s "$back/xywake" "$dst"; then swap "$back/xywake" "$old"; fi' EXIT
swap xywake "$new"
trap - EXIT
