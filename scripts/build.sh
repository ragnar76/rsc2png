#!/bin/sh
# Build stage: release and sanitizer binaries. Exit 1 with a clear last line on failure.
cd "$(dirname "$0")/.." || exit 1
set -- src/*.c
[ -e "$1" ] || { echo "no sources in src/ yet"; exit 1; }
make --no-print-directory all san || { echo "make failed"; exit 1; }
