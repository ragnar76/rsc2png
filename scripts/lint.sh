#!/bin/sh
# Lint stage: cppcheck, gcc -fanalyzer, clang --analyze over src/*.c.
# Exit 0 = clean, 77 = nothing to lint yet, 3 = tool missing, 1 = findings.
cd "$(dirname "$0")/.." || exit 1
set -- src/*.c
[ -e "$1" ] || { echo "no sources in src/ yet"; exit 77; }
for t in cppcheck gcc clang; do
  command -v "$t" >/dev/null 2>&1 || { echo "$t is missing"; exit 3; }
done
PNGC=$(pkg-config --cflags libpng)
rc=0
cppcheck --error-exitcode=1 --enable=warning,portability --inline-suppr --quiet src/ || rc=1
for f in src/*.c; do
  # shellcheck disable=SC2086
  gcc -std=c99 -fanalyzer -fsyntax-only -Wall -Wextra -Wpedantic $PNGC "$f" || rc=1
  # shellcheck disable=SC2086
  clang --analyze -Xanalyzer -analyzer-werror -std=c99 $PNGC "$f" -o /dev/null || rc=1
done
exit $rc
