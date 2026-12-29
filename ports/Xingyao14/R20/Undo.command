#!/bin/bash
set -eu
cd "$(dirname "$0")"
if cmp -s zcperm.sh /Users/Shared/gpu/zcperm.sh;then bash ZeroCopy.command undo;fi
bash package/Undo.command
