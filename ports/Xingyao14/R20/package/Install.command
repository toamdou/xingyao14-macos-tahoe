#!/bin/bash
cd "$(dirname "$0")" || exit 1
set -o pipefail
bash Manage.command install 2>&1 | tee install.log
rc=$?
if [[ -p .result ]];then echo "$rc" > .result;fi
exit "$rc"
