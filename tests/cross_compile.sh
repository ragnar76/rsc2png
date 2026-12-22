#!/bin/sh
# Cross stage: every src/*.c must compile with the Atari cross compiler under
# -std=c99 -Wall -Wextra -Werror (no -Wpedantic: that compiler does not know it).
# Compile only (-c, no link). -fsyntax-only is not enough: it skips warnings such as unused-variable.
# Exit 0 = all compile, 1 = a source failed, 3 = SKIPPED (tool or headers missing;
# the last output line names what is missing).
cd "$(dirname "$0")/.." || exit 1
CC=${CROSS_CC:-m68k-atari-mint-gcc}
INC=${CROSS_INC:-/usr/m68k-atari-mint/include}
command -v "$CC" >/dev/null 2>&1 || { echo "cross compiler $CC is not installed"; exit 3; }
[ -d "$INC" ] || { echo "cross headers directory $INC is missing (libpng for m68k-atari-mint)"; exit 3; }
set -- src/*.c
[ -e "$1" ] || { echo "no sources in src/ yet"; exit 1; }
rc=0
for f in "$@"; do
  "$CC" -std=c99 -Wall -Wextra -Werror -I"$INC" -c -o /dev/null "$f" || { echo "cross: $f does not compile"; rc=1; }
done
[ $rc -eq 0 ] && echo "cross: $# files compile with $CC"
exit $rc
