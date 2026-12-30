#!/bin/bash
# full.sh <mesboot step>: power the GPU up (bringup5.sh), open the doorbells, unhalt the CP and start MES with the GART,
# then run one mesboot step with its options from the environment (phxboot: MC=1 CS=1 ADOPT=1 GFX=1 AG=1 ... kiqsched).
# Run as root (phxboot) or as a user with sudo.
set -eo pipefail
if [ $# -lt 1 ]; then
  echo "Usage: full.sh <mesboot step>" >&2
  exit 2
fi
SUDO=""; [ "$(id -u)" = 0 ] || SUDO=sudo
bash /Users/Shared/gpu/bringup5.sh >/var/log/phxboot-bringup5.log 2>&1
$SUDO /Users/Shared/gpu/phxctl/phxctl wreg 0xDE0 1 | tail -1
$SUDO /Users/Shared/gpu/phxctl/phxctl wreg 0xA802 0 | tail -1
$SUDO /Users/Shared/gpu/phxctl/phxctl wreg 0xA803 0x01000000 | tail -1
$SUDO /Users/Shared/gpu/phxctl/mesboot gart
$SUDO /Users/Shared/gpu/phxctl/mesboot mes
$SUDO env \
  MESBOOT_SDMA="${SDMA:-0}" MESBOOT_MC="${MC:-}" MESBOOT_CS="${CS:-}" MESBOOT_VMT="${VMT:-}" \
  PTE_SYS="${PS:-}" PTE_NOFB="${NF:-}" FAULT_DEFAULT="${FD:-}" PT_SYS="${PTS:-}" VARONLY="${VAR:-}" \
  PTE_EXTRA="${PX:-}" ROOT_FL="${RF:-}" AGPTEST="${AGP:-}" CTX0_OFF="${C0:-}" VM8="${V8:-}" \
  VM8_MT="${VMT8:-}" IB0="${IB0:-}" VM8_FLAT="${FLAT:-}" VM8_SYS="${VSYS:-}" ADOPT="${ADOPT:-}" \
  MESBOOT_GFX="${GFX:-}" ADOPT_GFX="${AG:-}" VM8_IBSYS="${IBSYS:-}" VM8_HI="${VHI:-}" \
  /Users/Shared/gpu/phxctl/mesboot "$1" 2>&1 | tail -12
