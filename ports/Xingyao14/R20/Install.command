#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash package/Manage.command install
if ! cmp -s zcperm.sh /Users/Shared/gpu/zcperm.sh;then
 if [[ -f /Users/Shared/gpu/zcperm-disable && $(stat -f %m /Users/Shared/gpu/zcperm-disable) == 1798536717 ]];then bash ZeroCopy.command install
 else echo '保留原零拷贝设置，未匹配本次自动回退记录。';fi
fi
bash Audit.command
