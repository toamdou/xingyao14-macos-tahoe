#!/bin/bash
# Add the v62 auto-registration copy without touching R14's tracked original.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
name=PhxAV1VideoEncoder.bundle
src=/Library/Video/Plug-Ins/$name
parent=/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU/VideoPlugIns
dst=$parent/$name
backup=/var/root/Xingyao-R15/av1-path
check() {
    (
        cd "$1"
        [[ $(find . ! -type d | wc -l) -eq 3 && -z $(find . ! -type d ! -type f -print) ]]
        shasum -a 256 -c <<'SUM'
6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b  Contents/_CodeSignature/CodeResources
8ba3289b0808c62da6c7a0db3efa537c40a5b53932630ca949c5378acaa0a2ad  Contents/MacOS/PhxAV1VideoEncoder
5c4f08041069fa95df8d1647d5af633a2f6cae78d4d31e60eb5582b6479ef281  Contents/Info.plist
SUM
        codesign --verify --strict .
    )
}
case ${1:-check} in
    check) check "$src"; exit ;;
    test) check "${2:?bundle path}"; exit ;;
    install|undo) [[ $EUID == 0 ]] ;;
    *) exit 2 ;;
esac
umask 077
dir=$parent
while [[ $dir != / ]]; do
    [[ -d $dir && ! -L $dir && $(stat -f %u "$dir") == 0 ]]
    (( (8#$(stat -f %Lp "$dir") & 022) == 0 ))
    dir=$(dirname "$dir")
done
if [[ $1 == undo ]]; then
    [[ -f $backup/was-absent && ! -L $dst && ! -e $backup/removed ]]
    check "$dst"
    mv "$dst" "$backup/removed"
    exit
fi
check "$src"
[[ ! -e $dst && ! -L $dst && ! -e $backup ]]
mkdir "$backup"
ditto "$src" "$backup/$name"
check "$backup/$name"
touch "$backup/was-absent"
stage=$(mktemp -d "$parent/.av1.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
ditto "$backup/$name" "$stage/$name"
chown -R root:wheel "$stage/$name"
chmod -R u=rwX,go=rX "$stage/$name"
check "$stage/$name"
mv -n "$stage/$name" "$dst"
[[ ! -e $stage/$name ]]
check "$dst"
