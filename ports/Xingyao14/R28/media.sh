set -eu
export TMPDIR=$PWD/tmp CLANG_MODULE_CACHE_PATH=$PWD/tmp/modules
u=../R27/Wujie/scripts/macmini/phxva
clang -std=c11 -I"$u" -fsanitize=address,undefined -fno-sanitize-recover=all vcn.c -o tmp/vcn
tmp/vcn
clang -I"$u" -framework IOKit -framework Foundation -framework CoreVideo -framework IOSurface -framework CoreFoundation surfaces.m -o tmp/surfaces
health(){ [[ $(sysctl -n debug.phx_hang_kills) = 0 && $(sysctl -n debug.phxvcn_stat) = 'vcn 1 stuck 0 '*'lost fences 0 '* && $(sysctl -n debug.phxmmvm) = 1 && ! -e /Users/Shared/gpu/vcnup/off && ! -e /var/db/vcnboot.pending ]]; }
health
tmp/surfaces
health
