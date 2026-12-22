"""AC-1 on the real files in rsrc/: one PNG per G_IMAGE/G_ICON/G_CICON object.

Compares the number of PNGs the product writes with the independent object count.
Exit codes: 0 pass, 1 fail, 77 skipped (binary or rsrc/ missing).
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import count_objects  # noqa: E402

BIN = os.path.join(ROOT, "build", "rsc2png")
files = sorted(f for f in glob.glob(os.path.join(ROOT, "rsrc", "**", "*"), recursive=True)
               if f.lower().endswith(".rsc"))
if "--count-only" in sys.argv:  # oracle self-check: needs no product
    for f in files:
        print(os.path.relpath(f, ROOT), count_objects.count_png(open(f, "rb").read()))
    sys.exit(0 if files else 77)
if not files:
    print("rsrc/ missing or empty")
    sys.exit(77)
if not os.path.exists(BIN):
    print("product binary missing: build/rsc2png not built")
    sys.exit(77)
bad = 0
for f in files:
    want = count_objects.count_png(open(f, "rb").read())["total"]
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run([BIN, "-o", d, f], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            print("FAIL  %s: timeout" % os.path.relpath(f, ROOT))
            bad += 1
            continue
        got = len(glob.glob(os.path.join(d, "*.png")))
    # SPEC.md section 5: a file without any exportable object gives a message and exit 1
    ok = (r.returncode == 0 if want else (r.returncode != 0 and bool(r.stderr))) and got == want
    print(("PASS  " if ok else "FAIL  ") + "%s: expected %d png, got %d (exit %d)"
          % (os.path.relpath(f, ROOT), want, got, r.returncode))
    bad += not ok
sys.exit(1 if bad else 0)
