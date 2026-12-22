#!/bin/sh
# Start a program on the emulated Atari (Hatari/EmuTOS) with a command line, via Pexec.
# usage: atari_run.sh HOSTDIR PROG MKDIR ARGS
#   HOSTDIR  host folder shown as drive C: (program and input files in it, names in 8.3)
#   PROG     program path on the Atari, e.g. C:\RSC2PNG.PRG
#   MKDIR    directory to create before the start, or - for none
#   ARGS     the command line as one string (at most 126 characters)
# The result (C:\RESULT.TXT, written by starter.c) is read back and printed. Exit codes:
#   0 the program ran and returned 0       1 anything else (program absent, non-zero exit,
#   mkdir failed, no result file)          77 Hatari, EmuTOS image or cross compiler missing
here=$(cd "$(dirname "$0")" && pwd)
[ $# -eq 4 ] || { echo "usage: atari_run.sh HOSTDIR PROG MKDIR ARGS"; exit 2; }
hostdir=$1; prog=$2; mk=$3; args=$4
command -v m68k-atari-mint-gcc >/dev/null 2>&1 || { echo "m68k-atari-mint-gcc is missing"; exit 77; }
mkdir -p "$hostdir/AUTO" || exit 1
if [ ! -f "$hostdir/AUTO/STARTER.PRG" ]; then
  m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror "$here/starter.c" -o "$hostdir/AUTO/STARTER.PRG" \
    || { echo "cross build of the starter failed"; exit 1; }
fi
rm -f "$hostdir/RESULT.TXT"
printf '%s\r\n%s\r\n%s\r\n' "$prog" "$mk" "$args" > "$hostdir/RUN.TXT"
"$here/run_hatari.sh" "$hostdir" "${ATARI_VBLS:-1500}"; rc=$?
[ $rc -eq 77 ] && exit 77
[ $rc -eq 0 ] || { echo "Hatari run failed ($rc)"; exit 1; }
[ -f "$hostdir/RESULT.TXT" ] || { echo "no result file: the starter did not run"; exit 1; }
res=$(tr -d '\r' < "$hostdir/RESULT.TXT")
echo "$res"
[ "$(echo "$res" | tail -n 1)" = "exit 0" ] || exit 1
exit 0
