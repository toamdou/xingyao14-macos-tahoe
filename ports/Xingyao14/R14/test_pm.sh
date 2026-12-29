#!/bin/bash
# Exercise the production function without accessing the real GPU or sysctl.
set -eu
cd "$(dirname "$0")"
eval "$(sed -n '/^prepare_pm()/,/^}/p' phxboot.sh)"
G=$(mktemp -d)
trap 'rm -rf "$G"' EXIT
export G
mkdir "$G/phxctl"
cat > "$G/phxctl/phxctl" <<'SH'
#!/bin/bash
[[ $* = 'regs 0x3ac7' && ! -e $G/fail ]] && touch "$G/open"
SH
chmod +x "$G/phxctl/phxctl"
sysctl(){
    [[ -e $G/open ]] || return 1
    if [[ $1 = -n ]]; then printf '0\n0\n%s\n' "$mode"; fi
    return 0
}
mode=0
prepare_pm
mode=1
if prepare_pm; then exit 1; fi
mode=0
touch "$G/fail"
if prepare_pm; then exit 1; fi
echo 'PASS lazy registration, bad readback and failed probe'
