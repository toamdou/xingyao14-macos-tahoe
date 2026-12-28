#!/bin/bash
set -eu
cd "$(dirname "$0")"
select op in balanced cool original speed sharing auto off trial "Install ICC" "Remove ICC" "60s health" "WiFi speed test (uses data)" quit; do
 case "$op" in
  balanced|cool|original|speed|sharing|auto|off) /bin/bash ./service.sh "$op";;
  trial) read -r -p '灰屏或硬锁风险。输入 YES 临时试用 90 秒 ' yes; if [[ $yes = YES ]]; then /bin/bash ./service.sh trial; fi;;
  "Install ICC") /bin/bash ./color.sh add;;
  "Remove ICC") /bin/bash ./color.sh remove;;
  "60s health") /bin/bash ./Health.command;;
  WiFi*) /bin/bash ./WiFi-Test.command;;
  quit) exit 0;;
 esac
done
