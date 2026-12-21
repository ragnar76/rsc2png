"""Test harness for rsc2png.

  run_tests.py --selftest   checks the harness itself; needs no product
  run_tests.py              runs the product tests against build/rsc2png and build/rsc2png-san

Exit codes: 0 all passed, 1 a test failed, 77 product binary missing (stage is SKIPPED).
Output file names are not hardcoded: tests collect *.png in the output directory.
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
import pngcmp  # noqa: E402
import rscgen  # noqa: E402
import test_objects  # noqa: E402

BINARIES = [os.path.join(ROOT, "build", n) for n in ("rsc2png", "rsc2png-san")]
FAILED = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (": " + detail if detail and not ok else ""))
    if not ok:
        FAILED.append(name)


# ---------------------------------------------------------------- self-test

def selftest():
    data = rscgen.checker(16, 4)
    mask = rscgen.full(16, 4)
    blob, expected = rscgen.mono_icon_rsc(data, mask)
    counts = count_objects.count_objects(blob)
    check("selftest: generator output is a valid rsc with one G_ICON",
          counts == {"image": 0, "icon": 1, "cicon": 0}, str(counts))
    check("selftest: expected grid has the encoded size",
          len(expected) == 4 and len(expected[0]) == 16)
    check("selftest: black where data=1, white where data=0",
          expected[0][0] == (255, 255, 255, 255) and expected[0][1] == (0, 0, 0, 255))
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.png")
        pngcmp.write_png(p, expected)
        check("selftest: png round trip is exact", pngcmp.diff(pngcmp.load_rgba(p), expected) is None)
        bad = [row[:] for row in expected]
        bad[2][3] = (1, 2, 3, 255)
        check("selftest: compare detects a one-pixel difference",
              pngcmp.diff(pngcmp.load_rgba(p), bad) is not None)
        check("selftest: compare detects a size difference",
              pngcmp.diff(pngcmp.load_rgba(p), expected[:-1]) is not None)
    # masked pixel must come out transparent
    m2 = rscgen.checker(16, 4)
    _, exp2 = rscgen.mono_icon_rsc(data, m2)
    check("selftest: mask 0 gives alpha 0", any(px[3] == 0 for row in exp2 for px in row))
    try:
        count_objects.count_objects(blob[:20])
        check("selftest: counter rejects a truncated file", False)
    except ValueError:
        check("selftest: counter rejects a truncated file", True)


# ------------------------------------------------------------ product tests

def run(binary, args, cwd, timeout=10):
    try:
        return subprocess.run([binary] + args, cwd=cwd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None


def product_tests(binary):
    tag = os.path.basename(binary)
    with tempfile.TemporaryDirectory() as d:
        # AC-7: wrong arguments and missing file
        r = run(binary, [], d)
        check("AC-7 %s: no arguments -> message and non-zero exit" % tag,
              r is not None and r.returncode != 0 and bool(r.stderr or r.stdout), "")
        r = run(binary, [os.path.join(d, "missing.rsc")], d)
        check("AC-7 %s: missing file -> message and non-zero exit" % tag,
              r is not None and r.returncode != 0 and r.stderr, "")
        # AC-8: --version and --help
        for opt in ("--version", "--help"):
            r = run(binary, [opt], d)
            check("AC-8 %s: %s exits 0 with output" % (tag, opt),
                  r is not None and r.returncode == 0 and r.stdout, "")
        # AC-6: truncated and zero-length input, with timeout
        blob, _ = rscgen.mono_icon_rsc(rscgen.checker(16, 4), rscgen.full(16, 4))
        for n in (0, 10, 36, len(blob) // 2):
            p = os.path.join(d, "trunc%d.rsc" % n)
            open(p, "wb").write(blob[:n])
            r = run(binary, ["-o", os.path.join(d, "o%d" % n), p], d)
            check("AC-6 %s: %d-byte truncation -> clean error, no hang or crash" % (tag, n),
                  r is not None and r.returncode in (1, 2) and bool(r.stderr)
                  and not r.stderr.startswith(b"=="),
                  "" if r is None else "exit %d" % r.returncode)
        # AC-1/AC-2/AC-4: synthetic mono icon with a partly transparent mask
        data, mask = rscgen.checker(16, 4), rscgen.checker(16, 4)
        blob, expected = rscgen.mono_icon_rsc(data, mask)
        p = os.path.join(d, "mono.rsc")
        open(p, "wb").write(blob)
        out = os.path.join(d, "out")
        r = run(binary, ["-o", out, p], d)
        pngs = sorted(glob.glob(os.path.join(out, "*.png")))
        check("AC-1 %s: one PNG for one G_ICON" % tag,
              r is not None and r.returncode == 0 and len(pngs) == 1,
              "" if r is None else "exit %d, %d png" % (r.returncode, len(pngs)))
        if len(pngs) == 1:
            check("AC-2/AC-4 %s: mono icon is pixel-exact incl. mask" % tag,
                  pngcmp.diff(pngcmp.load_rgba(pngs[0]), expected) is None,
                  str(pngcmp.diff(pngcmp.load_rgba(pngs[0]), expected)))


def main():
    if "--selftest" in sys.argv:
        selftest()
        test_objects.selftest(check)
    else:
        present = [b for b in BINARIES if os.path.exists(b)]
        if not present:
            print("product binary missing: build/rsc2png not built")
            return 77
        for b in present:
            product_tests(b)
            test_objects.product_tests(b, check)
    print("%d failed" % len(FAILED) if FAILED else "all passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
