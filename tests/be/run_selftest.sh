#!/bin/sh
# AC-5 starter and comparison, proven on the emulated Atari without the product (T-0017).
# Cross-builds starter and probes, then runs them in Hatari/EmuTOS. Exit 77 = SKIPPED
# (m68k-atari-mint-gcc, Hatari or the EmuTOS image missing), 0 = all cases ok, 1 = failed.
here=$(cd "$(dirname "$0")" && pwd)
command -v m68k-atari-mint-gcc >/dev/null 2>&1 || { echo "m68k-atari-mint-gcc is missing"; exit 77; }
command -v hatari >/dev/null 2>&1 || { echo "hatari is missing"; exit 77; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is missing"; exit 77; }
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
fails=0
CC="m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror"
$CC "$here/argsprobe.c" -o "$d/ARGS.PRG" && $CC "$here/fcopy.c" -o "$d/FCOPY.PRG" || { echo "cross build of the probes failed"; exit 1; }
ok() { echo "ok   $1"; }
bad() { echo "FAIL $1"; fails=$((fails+1)); }

# run NAME EXPECTED_RC EXPECTED_TEXT PROG MKDIR ARGS  (fresh result files each time)
run() {
  name=$1; want=$2; text=$3; shift 3
  out=$("$here/atari_run.sh" "$d" "$@"); rc=$?
  [ $rc -eq 77 ] && { echo "$out"; exit 77; }
  if [ $rc -eq $want ] && echo "$out" | grep -q -- "$text"; then ok "$name (rc $rc, $(echo "$out" | tr '\n' ' '))"
  else bad "$name: rc $rc (wanted $want), output: $out"; fi
}

# 1. command line reaches the program: probe echoes it, read back on Linux
rm -f "$d/ARGS.TXT"
run "args reach the program" 0 "exit 0" 'C:\ARGS.PRG' - 'exit=0 in.rsc -o OUT second'
got=$(tr -d '\r' < "$d/ARGS.TXT" 2>/dev/null | tr '\n' '|')
[ "$got" = "argc 6|[exit=0]|[in.rsc]|[-o]|[OUT]|[second]|" ] && ok "args file as expected: $got" || bad "args file wrong: $got"

# 2. program exits non-zero -> mechanism fails and says so
run "non-zero exit fails" 1 "exit 3" 'C:\ARGS.PRG' - 'exit=3'
# 3. program absent -> mechanism fails
run "absent program fails" 1 "pexec error -33" 'C:\NOPE.PRG' - 'x'
# 4. output directory: created, then reported as existing, never silent
run "directory is created" 0 "mkdir ok" 'C:\ARGS.PRG' 'C:\OUT' 'exit=0'
[ -d "$d/OUT" ] && ok "OUT exists on the host" || bad "OUT was not created"
run "existing directory is reported" 0 "mkdir exists" 'C:\ARGS.PRG' 'C:\OUT' 'exit=0'
# command line longer than 126 characters is refused, not cut
long=$(printf 'a%.0s' $(seq 1 130))
run "too long command line refused" 1 "cmdline too long" 'C:\ARGS.PRG' - "$long"

# 5. 8.3 shortening and comparison by content: two PNGs copied to long names on the Atari
python3 -I - "$d" <<'PY'
import sys
from PIL import Image
d = sys.argv[1]
for n, c in (("IN1.PNG", (200, 10, 10, 255)), ("IN2.PNG", (10, 10, 200, 255))):
    Image.new("RGBA", (6, 3), c).save(d + "/" + n)
PY
mkdir "$d/linux" "$d/linux2"
cp "$d/IN1.PNG" "$d/linux/output_one.png"; cp "$d/IN1.PNG" "$d/linux2/image_0001.png"
cp "$d/IN1.PNG" "$d/linux/output_two.png"; cp "$d/IN1.PNG" "$d/linux2/image_0002.png"
# in2: a different picture for the pixel case
mkdir "$d/linux3"; cp "$d/IN1.PNG" "$d/linux3/output_one.png"; cp "$d/IN2.PNG" "$d/linux3/output_two.png"
rm -rf "$d/OUT"
run "copy to long names" 0 "mkdir ok" 'C:\FCOPY.PRG' 'C:\OUT' 'IN1.PNG C:\OUT\output_one.png C:\OUT\output_two.png'
ls "$d/OUT" | tr '\n' ' '; echo "(host view of C:\\OUT)"
if python3 -I "$here/pngset_cmp.py" "$d/linux" "$d/OUT"; then ok "real Atari PNGs equal Linux PNGs by content (names shortened)"; else bad "equal sets reported different"; fi
if python3 -I "$here/pngset_cmp.py" "$d/linux3" "$d/OUT"; then bad "different picture was not detected"; else ok "real Atari run with a different picture is reported different"; fi

# 6. collision after shortening: both long names become one file on the Atari
rm -rf "$d/OUT"
run "copy to colliding names" 0 "mkdir ok" 'C:\FCOPY.PRG' 'C:\OUT' 'IN1.PNG C:\OUT\image_0001.png C:\OUT\image_0002.png'
ls "$d/OUT" | tr '\n' ' '; echo "(host view of C:\\OUT)"
out=$(python3 -I "$here/pngset_cmp.py" "$d/linux2" "$d/OUT"); rc=$?
echo "$out" | sed 's/^/     /'
if [ $rc -ne 0 ] && echo "$out" | grep -q "COLLISION" && echo "$out" | grep -q "COUNT: 2 PNG files on Linux, 1 on Atari"; then ok "collision and lost file reported"; else bad "collision not reported (rc $rc)"; fi

[ $fails -eq 0 ] || { echo "$fails case(s) failed"; exit 1; }
echo "starter and comparison work under Hatari/EmuTOS"
