#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR="$PWD/tmp"
mkdir -p "$TMPDIR"
t=$(mktemp -d "$TMPDIR/av1.XXXXXX")
trap 'rm -rf "$t"' EXIT
flags=(-fobjc-arc -framework AVFoundation -framework VideoToolbox -framework Foundation -framework CoreVideo -framework CoreMedia)
clang -O2 -c XYAV1Discovery.c -o XYAV1Discovery.o
clang "${flags[@]}" writer.m XYAV1Discovery.o -o "$t/writer"
clang "${flags[@]}" -Wno-deprecated-declarations movie.m -o "$t/movie"
clang "${flags[@]}" ../R18/discovery.m XYAV1Discovery.o -o "$t/encode"
clang "${flags[@]}" ../R18/decode.m XYAV1Discovery.o -o "$t/decode"
clang "${flags[@]}" -I../R17 ../R18/sample.m XYAV1Discovery.o -o "$t/makeframes"
cd "$t"
mkdir frames
for stage in writer movie encode makeframes decode; do
  [[ $(sysctl -n debug.phx_hang_kills) == 0 ]] && sysctl -n debug.phxvcn_stat | grep -q '^vcn 1 stuck 0 ' || exit 1
  case $stage in
    writer) ./writer sample;;
    movie) ./movie default;;
    encode) ./encode av1 require;;
    makeframes) ./makeframes av1;;
    decode) ./decode;;
  esac
  sysctl -n debug.phxvcn_stat | cut -c1-145
done
