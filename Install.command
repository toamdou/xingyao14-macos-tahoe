#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
curl --proto '=https' --proto-redir '=https' --retry 2 -fsSL 'https://github.com/toamdou/xingyao14-macos-tahoe/releases/download/1.0/Xingyao14-All-1.0.zip' -o "$dir/package.zip"
echo '0f93c7d14ffa41cdd8e33c60d68f76bec28218a3de159140e164b2c203f6a8fc  package.zip' | (cd "$dir" && shasum -a 256 -c -)
unzip -q "$dir/package.zip" -d "$dir"
bash "$dir/Xingyao14-All-1.0/Install.command" "$@"
