#!/bin/bash
set -eu
cd "$(dirname "$0")/../Wujie"
export GIT_TERMINAL_PROMPT=0
git fetch --no-tags origin refs/heads/main
git log -1 --oneline FETCH_HEAD
git diff --stat 190221c091b377fd38fe717d44ea03d75092db34 FETCH_HEAD -- '*S0ix*' '*cppc*' '*power*' '*Bar*' '*phxfb*' '*PhxBringup*' '*Metal*' '*phxva*'
