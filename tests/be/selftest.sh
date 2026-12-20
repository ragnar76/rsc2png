#!/bin/sh
# Proves the AC-5 mechanism without the product: cross-build a probe with
# m68k-atari-mint-gcc, run it in Hatari/EmuTOS, expect "big". Exit 77 = SKIPPED.
here=$(cd "$(dirname "$0")" && pwd)
command -v m68k-atari-mint-gcc >/dev/null 2>&1 || { echo "m68k-atari-mint-gcc is missing"; exit 77; }
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
mkdir "$d/AUTO"
m68k-atari-mint-gcc -std=c99 -Wall -Wextra "$here/endian_probe.c" -o "$d/AUTO/PROBE.PRG" || { echo "cross build failed"; exit 1; }
"$here/run_hatari.sh" "$d" 1500; rc=$?
[ $rc -eq 77 ] && exit 77
got=$(tr -d '\r' < "$d/BE.TXT" 2>/dev/null)
[ "$got" = "big" ] || { echo "probe did not report big-endian (got: $got)"; exit 1; }
echo "big-endian run under Hatari/EmuTOS works"
