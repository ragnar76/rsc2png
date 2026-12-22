"""T-0013 checks: free images (rsh_frimg table of BITBLK offsets) -> <stem>_<k>_freeimage.png.

Expected pixels come from tests/rscgen_objs.py (independent of the product). Damaged files are made
here by patching generator output with struct. k is the table position (decision of T-0013: a skipped
entry leaves a gap); a BITBLK is exported once, at its first table position; BITBLKs of G_IMAGE
objects are not exported again. Both rules are not in SPEC.md (reported as spec gaps).
Run: python3 -I tests/test_freeimage.py [--selftest]
Exit: 0 all passed, 1 a check failed, 77 a binary is missing.
Names are not shortened: host Linux run only (not valid for the Atari run).
"""
import glob
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pngcmp  # noqa: E402
import rscgen_objs as g  # noqa: E402

BINS = [os.path.join(ROOT, "build", b) for b in ("rsc2png", "rsc2png-san")]
FAILED = []
ENV = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1", ASAN_OPTIONS="detect_leaks=1")
SAN = (b"Sanitizer", b"runtime error", b"==ERROR")
BAD = (b"not exported yet", b"not implemented")


def check(name, ok, detail=""):
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else " (%s)" % detail))
    if not ok:
        FAILED.append(name)


def grid(w, h, f):
    return [[1 if f(x, y) else 0 for x in range(w)] for y in range(h)]


def hdrword(b, i):
    return struct.unpack_from(">H", b, 2 * i)[0]


def setword(b, i, v):
    b = bytearray(b)
    struct.pack_into(">H", b, 2 * i, v)
    return bytes(b)


def frimg_off(b):
    return hdrword(b, 8)


def set_entry(b, k, v):
    b = bytearray(b)
    struct.pack_into(">I", b, frimg_off(b) + 4 * k, v)
    return bytes(b)


def get_entry(b, k):
    return struct.unpack_from(">I", b, frimg_off(b) + 4 * k)[0]


def run(binary, blob, extra=()):
    """Returns (result, {name: grid}, d) with PNGs of the run."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.rsc")
        open(p, "wb").write(blob)
        out = os.path.join(d, "out")
        try:
            r = subprocess.run([binary, "-o", out, p] + list(extra), cwd=d, env=ENV,
                               capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return None, {}
        pngs = {os.path.basename(f): pngcmp.load_rgba(f) for f in glob.glob(os.path.join(out, "*.png"))}
        return r, pngs


def clean(r):
    return r is not None and not any(t in r.stderr for t in SAN + BAD) and r.returncode in (0, 1)


def px(rows, w):
    return g.image_expected(rows, w)


A = grid(16, 4, lambda x, y: x % 2 == y % 2)
B = grid(32, 3, lambda x, y: x < 10 or y == 2)
C = grid(16, 2, lambda x, y: x == 3)


def suite(binary):
    tag = os.path.basename(binary)

    def name(s):
        return "%s: %s" % (tag, s)

    def same(pngs, nm, exp):
        return nm in pngs and pngcmp.diff(pngs[nm], exp) is None

    # AC-2 several free images, k 0,1,2
    blob, exp = g.build([], [(A, 16), (B, 32), (C, 16)])
    r, p = run(binary, blob)
    check(name("AC-2 three free images: exit 0, exactly t_0/1/2_freeimage.png, pixel-exact"),
          clean(r) and r.returncode == 0 and sorted(p) == ["t_0_freeimage.png", "t_1_freeimage.png", "t_2_freeimage.png"]
          and all(same(p, "t_%d_freeimage.png" % k, exp[k]) for k in range(3)),
          "" if r is None else "exit %d %s" % (r.returncode, sorted(p)))

    # AC-3 free image only: exit 0, one PNG
    blob, exp = g.free_image_only()
    r, p = run(binary, blob)
    check(name("AC-3 free image only: exit 0, one PNG t_0_freeimage.png"),
          clean(r) and r.returncode == 0 and list(p) == ["t_0_freeimage.png"] and same(p, "t_0_freeimage.png", exp[0]))
    # AC-3 3 objects + 1 free image
    img = grid(16, 3, lambda x, y: x < 4)
    ic_d = grid(16, 8, lambda x, y: x == y)
    ic_m = grid(16, 8, lambda x, y: True)
    blob, exp = g.build([("icon", ic_d, ic_m), ("image", img, 16), ("icon", ic_d, ic_m)], [(A, 16)])
    r, p = run(binary, blob)
    check(name("AC-3 3 objects + 1 free image: exit 0, 4 PNG, free one pixel-exact"),
          clean(r) and r.returncode == 0 and len(p) == 4 and same(p, "t_0_freeimage.png", exp[3]),
          "" if r is None else "exit %d %s" % (r.returncode, sorted(p)))
    # neither: message + non-zero
    r, p = run(binary, g.object_less())
    check(name("AC-3 no object and no free image: message, exit 1, no PNG"),
          clean(r) and r.returncode == 1 and r.stderr and not p)

    # AC-5 duplicate pointers (spec gap: exported once at first position)
    blob3, exp3 = g.build([], [(A, 16), (B, 32), (C, 16)])
    d = set_entry(set_entry(blob3, 1, get_entry(blob3, 0)), 2, get_entry(blob3, 1))
    r, p = run(binary, d)
    check(name("dup pointers A,A,B: A once (k=0), B at k=2, exit 0 (spec gap: gap in k, no renumbering)"),
          clean(r) and r.returncode == 0 and sorted(p) == ["t_0_freeimage.png", "t_2_freeimage.png"]
          and same(p, "t_0_freeimage.png", exp3[0]) and same(p, "t_2_freeimage.png", exp3[1]),
          "" if r is None else "exit %d %s" % (r.returncode, sorted(p)))

    # AC-5 pointer to a BITBLK of a G_IMAGE object
    blob, exp = g.build([("image", img, 16)], [(A, 16), (B, 32)])
    objbb = struct.unpack_from(">H", blob, 2 * 4)[0]  # bitblk table offset: first BITBLK = the object's
    d = set_entry(blob, 0, objbb)
    r, p = run(binary, d)
    check(name("AC-5 free entry 0 points to a G_IMAGE BITBLK: not exported twice (object PNG and k=1 only)"),
          clean(r) and r.returncode == 0 and len(p) == 2 and "t_0_freeimage.png" not in p and same(p, "t_1_freeimage.png", exp[2]),
          "" if r is None else "exit %d %s" % (r.returncode, sorted(p)))
    # same without the pointer redirected: object PNG plus both free images
    r, p = run(binary, blob)
    check(name("AC-3 object image + 2 free images: 3 PNG"), clean(r) and r.returncode == 0 and len(p) == 3)

    # AC-4 bad pointer in the middle: gap, partial export, exit 1
    blob, exp = g.build([], [(A, 16), (B, 32), (C, 16)])
    for label, bad in (("beyond the file", 0x00FFFFF0), ("0xFFFFFFFF", 0xFFFFFFFF),
                       ("straddles EOF", len(blob) - 6), ("zero", 0), ("below the 36-byte header", 35),
                       ("inside header 10", 10), ("exactly 36 (object table start)", 36)):
        d = set_entry(blob, 1, bad)
        r, p = run(binary, d)
        ok = clean(r) and r.returncode == 1 and r.stderr and "t_1_freeimage.png" not in p
        if bad == 36:
            # offset 36 is inside the file, past the header: the product reads it as BITBLK
            # (garbage or sane); only no crash and a defined exit are required
            ok = clean(r)
        else:
            ok = ok and same(p, "t_0_freeimage.png", exp[0]) and same(p, "t_2_freeimage.png", exp[2])
        check(name("AC-4 bad pointer in the middle (%s): k=1 skipped, k=0 and k=2 exported, exit 1, message" % label),
              ok, "" if r is None else "exit %d %s %r" % (r.returncode, sorted(p), r.stderr[:80]))

    # T-0023: a pointer into the 36-byte RSHDR whose 14 bytes read as a valid BITBLK must be rejected.
    # Byte layout of a BITBLK: pdata u32, wb u16, hl u16, x, y, color u16 (14 bytes, big-endian).
    # RSHDR words (u16): w0 vrsn, w1 object, w2 tedinfo, w3 iconblk, w4 bitblk, w5 frstr, w6 string, ...
    # Pointer 0: pdata = w0:w1 = 0:36 (inside the file), wb = w2 = 2, hl = w3 = 1, i.e. a 16x1 image.
    # In a file with no objects, no TEDINFO and no ICONBLK, w1..w3 are 0 and free to set; the counts stay 0.
    # (Offsets above 0 are not usable: w4..w9 and the counts are needed as real values, and the 14 bytes
    # would then give wb*hl far beyond the file or a pdata beyond it.)
    blob, exp = g.build([], [(A, 16), (B, 32), (C, 16)])
    d = bytearray(blob)
    struct.pack_into(">HHH", d, 2, 36, 2, 1)  # w1 object = 36, w2 tedinfo = 2, w3 iconblk = 1
    d = set_entry(bytes(d), 1, 0)
    pdata, wb_, hl_ = struct.unpack_from(">IHH", d, 0)
    check(name("T-0023 generator: the 14 bytes at offset 0 decode as a valid BITBLK (pdata 36, wb 2, hl 1)"),
          (pdata, wb_, hl_) == (36, 2, 1) and pdata + wb_ * hl_ <= len(d) and get_entry(d, 1) == 0)
    r, p = run(binary, d)
    check(name("T-0023 pointer 0 reads as valid BITBLK: k=1 rejected (no PNG, message, exit 1), k=0 and k=2 exported"),
          clean(r) and r.returncode == 1 and bool(r.stderr) and sorted(p) == ["t_0_freeimage.png", "t_2_freeimage.png"]
          and same(p, "t_0_freeimage.png", exp[0]) and same(p, "t_2_freeimage.png", exp[2]),
          "" if r is None else "exit %d %s %r" % (r.returncode, sorted(p), r.stderr[:80]))

    # AC-4 bad BITBLK fields of free image 1
    bbtab = hdrword(blob, 4)
    for label, off, val, size in (("wb 0", 4, 0, "H"), ("height 0", 6, 0, "H"), ("wb 257 (2056 px)", 4, 258, "H"),
                                  ("height 2049", 6, 2049, "H"), ("wb 0xFFFF", 4, 0xFFFF, "H"),
                                  ("height 0xFFFF", 6, 0xFFFF, "H"), ("data offset 0xFFFFFFFF", 0, 0xFFFFFFFF, "I"),
                                  ("data offset past end", 0, len(blob), "I"),
                                  ("data offset into header", 0, 10, "I")):
        d = bytearray(blob)
        struct.pack_into(">" + size, d, get_entry(blob, 1) + off, val)
        r, p = run(binary, bytes(d))
        ok = clean(r) and "t_1_freeimage.png" not in p or (label == "data offset into header" and clean(r))
        if label != "data offset into header":
            ok = ok and r is not None and r.returncode == 1 and bool(r.stderr) and \
                same(p, "t_0_freeimage.png", exp[0]) and same(p, "t_2_freeimage.png", exp[2])
        check(name("AC-4 BITBLK of free image 1 damaged (%s): safe, others exported" % label),
              ok, "" if r is None else "exit %d %s %r" % (r.returncode, sorted(p), r.stderr[:80]))

    # 2048 / 2049 wide
    for w, ok_exp in ((2048, True), (2049, False)):
        wide = grid(w, 1, lambda x, y: x % 3 == 0)
        blob, exp = g.build([], [(A, 16), (wide, w)])
        r, p = run(binary, blob)
        if ok_exp:
            ok = clean(r) and r.returncode == 0 and same(p, "t_1_freeimage.png", exp[1])
        else:
            ok = clean(r) and r.returncode == 1 and bool(r.stderr) and "t_1_freeimage.png" not in p \
                and same(p, "t_0_freeimage.png", exp[0])
        check(name("AC-4 free image %d px wide: %s" % (w, "exported pixel-exact" if ok_exp else
                                                      "skipped with message, other exported, exit 1")),
              ok, "" if r is None else "exit %d %s" % (r.returncode, sorted(p)))
    tall = grid(8, 2048, lambda x, y: x == y % 8)
    blob, exp = g.build([], [(tall, 8)])
    r, p = run(binary, blob)
    check(name("AC-4 free image 2048 px high: exported pixel-exact"),
          clean(r) and r.returncode == 0 and same(p, "t_0_freeimage.png", exp[0]))

    # file-level: corrupt rsh_frimg table
    blob, exp = g.build([], [(A, 16), (B, 32)])
    cases = [("table past end", setword(blob, 8, 0xFFF0)), ("table straddles EOF", setword(blob, 8, len(blob) - 4)),
             ("table in header", setword(blob, 8, 10)), ("table offset 0", setword(blob, 8, 0)),
             ("nimages 0xFFFF", setword(blob, 16, 0xFFFF)), ("nimages 0x7FFF", setword(blob, 16, 0x7FFF)),
             ("nimages one too many", setword(blob, 16, 3)), ("odd table offset past end", setword(blob, 8, 0xFFFF))]
    for label, d in cases:
        r, p = run(binary, d)
        check(name("AC-4/AC-7 rsh_frimg corrupt (%s): message, exit 1, no PNG" % label),
              clean(r) and r.returncode == 1 and bool(r.stderr) and not p,
              "" if r is None else "exit %d %s %r" % (r.returncode, sorted(p), r.stderr[:80]))
    # table offset 0 with nimages 0 is not a defect
    d = setword(setword(blob, 16, 0), 8, 0)
    r, p = run(binary, d)
    check(name("nimages 0 with frimg 0: no free image, no crash, exit 1 (nothing to export)"),
          clean(r) and r.returncode == 1 and not p)

    # nimages above 4096: cap
    n = 4100
    # many distinct BITBLKs: build a file by hand (header + bitblks + shared data + table)
    bb_off = 36
    data_off = bb_off + n * 14
    tab_off = data_off + 2
    total = tab_off + 4 * n
    f = bytearray(struct.pack(">18H", 0, 0, 0, 0, bb_off, 0, 0, data_off, tab_off, 0, 0, 0, 0, 0, n, 0, n, total & 0xFFFF))
    for i in range(n):
        f += struct.pack(">IHHHHH", data_off, 2, 1, 0, 0, 1)
    f += b"\xaa\x55"
    for i in range(n):
        f += struct.pack(">I", bb_off + 14 * i)
    assert len(f) == total
    r, p = run(binary, bytes(f))
    names = sorted(p)
    want = sorted("t_%d_freeimage.png" % k for k in range(4096))
    check(name("AC-4 nimages 4100 distinct: exactly 4096 PNG (k 0..4095), one message, exit 1"),
          clean(r) and r.returncode == 1 and names == want and r.stderr.count(b"\n") == 1,
          "" if r is None else "exit %d, %d png, stderr lines %d" % (r.returncode, len(names), r.stderr.count(b"\n")))
    ok4096 = len(p) == 4096 and all(pngcmp.diff(v, g.image_expected([[1, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0, 1]], 16)) is None
                                    for v in p.values())
    check(name("AC-4 capped export pixel-exact (0xAA55 row)"), ok4096)
    # exactly 4096 is no defect
    data_off2 = bb_off + 4096 * 14
    tab2 = data_off2 + 2
    f2 = bytearray(struct.pack(">18H", 0, 0, 0, 0, bb_off, 0, 0, data_off2, tab2, 0, 0, 0, 0, 0, 4096, 0, 4096,
                               (tab2 + 4 * 4096) & 0xFFFF))
    for i in range(4096):
        f2 += struct.pack(">IHHHHH", data_off2, 2, 1, 0, 0, 1)
    f2 += b"\xaa\x55"
    for i in range(4096):
        f2 += struct.pack(">I", bb_off + 14 * i)
    r, p = run(binary, bytes(f2))
    check(name("AC-4 nimages exactly 4096: all exported, exit 0"),
          clean(r) and r.returncode == 0 and len(p) == 4096, "" if r is None else "exit %d, %d png" % (r.returncode, len(p)))


def source_check():
    src = "".join(open(os.path.join(ROOT, "src", f)).read() for f in ("freeimage.c", "freeimage.h", "image.c"))
    check("AC-7 source has no 'not exported yet'/'not implemented' text for free images (main.c has it for colour icons, T-0011)",
          not any(t.decode() in src for t in BAD))


def selftest():
    """The suite must fail against stub binaries."""
    import stat
    with tempfile.TemporaryDirectory() as d:
        stubs = {"true": "#!/bin/sh\nexit 0\n", "false-msg": "#!/bin/sh\necho x >&2\nexit 1\n"}
        for n, body in stubs.items():
            p = os.path.join(d, n)
            open(p, "w").write(body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
            r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--binary", p],
                               capture_output=True)
            check("selftest: suite fails against stub '%s'" % n, r.returncode == 1)


def main():
    global FAILED
    if "--selftest" in sys.argv:
        selftest()
        return 1 if FAILED else 0
    bins = BINS
    if "--binary" in sys.argv:
        bins = [sys.argv[sys.argv.index("--binary") + 1]]
    for b in bins:
        if not os.path.exists(b):
            print("binary missing: %s" % b)
            return 77
    for b in bins:
        suite(b)
    if "--binary" not in sys.argv:
        source_check()
    print("%d failed" % len(FAILED) if FAILED else "all passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
