"""T-0006 extra checks: pixels of several sizes, index naming, 2048x2048, bad icon does not stop the
others, skipped types, hook removal (env RSC2PNG_LIST), hidden --list-objects, real-file icon index and size.
(Limits and the symlink policy are in tests/test_icon.py.)

Expected pixels come from tests/rscgen_objs.py (independent of the product); object offsets and
sizes of the real files are read here with struct, not with product code.
Run: python3 -I tests/test_icon_more.py [--selftest]
Exit: 0 all passed, 1 a check failed, 77 a binary is missing.
Real-file checks are SKIPPED (reported, not PASS) where rsrc/ is missing.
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
import count_objects  # noqa: E402
import pngcmp  # noqa: E402
import rscgen_objs as g  # noqa: E402

BINS = [os.path.join(ROOT, "build", b) for b in ("rsc2png", "rsc2png-san")]
FAILED = []
SKIPPED = []
ENV = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1",
           ASAN_OPTIONS="detect_leaks=1")
SAN = (b"Sanitizer", b"runtime error", b"==ERROR")


def check(name, ok, detail=""):
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else " (%s)" % detail))
    if not ok:
        FAILED.append(name)


def run(b, args, cwd, env=None):
    try:
        return subprocess.run([b] + args, cwd=cwd, env=env or ENV, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None


def clean(r):
    return r is not None and not any(t in r.stderr for t in SAN) and r.returncode in (0, 1)


def grid(w, h, f):
    return [[1 if f(x, y) else 0 for x in range(w)] for y in range(h)]


def icon_file(w, h, fd=lambda x, y: (x + 2 * y) % 3 == 0, fm=lambda x, y: (x * y) % 5 != 1):
    d, m = grid(w, h, fd), grid(w, h, fm)
    blob, exp = g.build([("icon", d, m)])
    return blob, exp[0]


def tables(blob):
    """(ICONBLK offset of the first icon, object offset): independent header read."""
    hd = struct.unpack(">18H", blob[:36])
    return hd[3], hd[1]


def patch(blob, off, fmt, *v):
    b = bytearray(blob)
    struct.pack_into(fmt, b, off, *v)
    return bytes(b)


def export(b, d, blob, name="t.rsc"):
    p = os.path.join(d, name)
    open(p, "wb").write(blob)
    out = os.path.join(d, "out")
    r = run(b, ["-o", out, p], d)
    return r, sorted(glob.glob(os.path.join(out, "*.png"))), out


def rejects(r, pngs):
    return (clean(r) and r.returncode == 1 and bool(r.stderr) and not pngs
            and (b"icon" in r.stderr or b"ob_spec" in r.stderr))


def pixel_cases(b, tag, d):
    for w, h in ((16, 8), (1, 1), (17, 3), (20, 6), (32, 2), (64, 64), (15, 5)):
        blob, exp = icon_file(w, h)
        r, pngs, out = export(b, d, blob)
        ok = clean(r) and r.returncode == 0 and len(pngs) == 1
        msg = pngcmp.diff(pngcmp.load_rgba(pngs[0]), exp) if ok else "exit/png count"
        check("AC-1/2/4 %s: icon %dx%d pixel-exact incl. alpha" % (tag, w, h), ok and msg is None,
              str(msg))
        if ok:
            check("AC-1 %s: icon %dx%d name <rsc>_<object index>_icon.png (index 1)" % (tag, w, h),
                  os.path.basename(pngs[0]) == "t_1_icon.png", os.path.basename(pngs[0]))
        for f in pngs:
            os.remove(f)
    # all four mask/data combinations, explicit
    d4 = [[1, 0, 1, 0]]
    m4 = [[1, 1, 0, 0]]
    blob, exp = g.build([("icon", d4, m4)])
    r, pngs, _ = export(b, d, blob)
    got = pngcmp.load_rgba(pngs[0])[0] if pngs else None
    check("AC-4 %s: data/mask 11 black, 01 white, 10 and 00 alpha 0 (P-0004)" % tag,
          got is not None and got[0] == (0, 0, 0, 255) and got[1] == (255, 255, 255, 255)
          and got[2][3] == 0 and got[3][3] == 0, str(got))
    for f in pngs:
        os.remove(f)
    # several icons, index = object-table index, counts equal (AC-3)
    icons = [("icon", grid(16, 4, lambda x, y, k=k: (x + k) % 3 == y % 2), grid(16, 4, lambda x, y: x > 1))
             for k in range(4)]
    blob, exp = g.build([icons[0], ("icon", *icons[1][1:]), icons[2], icons[3]])
    r, pngs, out = export(b, d, blob)
    names = sorted(os.path.basename(p) for p in pngs)
    check("AC-3 %s: 4 icons -> 4 PNG, indexes 1..4" % tag,
          clean(r) and r.returncode == 0 and names == ["t_%d_icon.png" % i for i in (1, 2, 3, 4)],
          str(names))
    ok = all(pngcmp.diff(pngcmp.load_rgba(os.path.join(out, "t_%d_icon.png" % (i + 1))), exp[i]) is None
             for i in range(4)) if len(names) == 4 else False
    check("AC-1 %s: 4 icons each pixel-exact under its object index" % tag, ok)
    for f in pngs:
        os.remove(f)


def size_rule_cases(b, tag, d):
    """P-0005: PNG size from ib_wicon/ib_hicon; ob_width/height, xicon/yicon, ib_char ignored."""
    blob, exp = icon_file(20, 6)
    ib, ob = tables(blob)
    bad = blob
    for off in (ob + 24 + 20, ob + 24 + 22):  # icon object ob_width, ob_height
        bad = patch(bad, off, ">H", 99)
    bad = patch(bad, ob + 24 + 20, ">H", 7)
    bad = patch(bad, ib + 12, ">H", 0xFFFF)   # ib_char
    bad = patch(bad, ib + 18, ">HH", 1234, 4321)  # ib_xicon, ib_yicon
    r, pngs, _ = export(b, d, bad)
    ok = clean(r) and r.returncode == 0 and len(pngs) == 1
    msg = pngcmp.diff(pngcmp.load_rgba(pngs[0]), exp) if ok else "exit/png"
    check("A4 %s: ob_width/height, ib_char, ib_xicon/yicon differ -> same PNG, size from ib_wicon/hicon" % tag,
          ok and msg is None, str(msg))
    for f in pngs:
        os.remove(f)
    # ib_ptext garbage must not be dereferenced
    bad = patch(blob, ib + 8, ">I", 0xFFFFFFF0)
    r, pngs, _ = export(b, d, bad)
    ok = clean(r) and r.returncode == 0 and len(pngs) == 1 and \
        pngcmp.diff(pngcmp.load_rgba(pngs[0]), exp) is None
    check("AC-6 %s: ib_ptext far outside the file is never dereferenced (exit 0, exact PNG)" % tag, ok)
    for f in pngs:
        os.remove(f)


def limit_cases(b, tag, d):
    blob, exp = icon_file(16, 8)
    ib, _ = tables(blob)
    W, H, PM, PD = ib + 22, ib + 24, ib, ib + 4
    size = len(blob)
    for name, bad in (
            ("width 0", patch(blob, W, ">H", 0)),
            ("height 0", patch(blob, H, ">H", 0)),
            ("width and height 0", patch(patch(blob, W, ">H", 0), H, ">H", 0)),
            ("width 2049 (limit 2048)", patch(blob, W, ">H", 2049)),
            ("height 2049 (limit 2048)", patch(blob, H, ">H", 2049)),
            ("width 0xFFFF", patch(blob, W, ">H", 0xFFFF)),
            ("width and height 0xFFFF", patch(patch(blob, W, ">H", 0xFFFF), H, ">H", 0xFFFF)),
            ("ib_pdata past the end", patch(blob, PD, ">I", size)),
            ("ib_pdata 0xFFFFFFFF (32-bit wrap)", patch(blob, PD, ">I", 0xFFFFFFFF)),
            ("ib_pdata 0xFFFFFFF0", patch(blob, PD, ">I", 0xFFFFFFF0)),
            ("ib_pdata one byte too late", patch(blob, PD, ">I", size - 16 * 8 // 8 + 1)),
            ("ib_pmask past the end", patch(blob, PM, ">I", size)),
            ("ib_pmask 0xFFFFFFFF (32-bit wrap)", patch(blob, PM, ">I", 0xFFFFFFFF)),
            ("ib_pmask one byte too late", patch(blob, PM, ">I", size - 16 * 8 // 8 + 1)),
            ("ib_pmask 0x80000000", patch(blob, PM, ">I", 0x80000000)),
            ("ICONBLK straddles the end", patch(blob, tables(blob)[1] + 24 + 12, ">I", size - 33)),
    ):
        r, pngs, _ = export(b, d, bad)
        check("AC-2/6 %s: %s -> message naming icon, exit 1, no PNG" % (tag, name), rejects(r, pngs),
              "" if r is None else "exit %d, %d png, %r" % (r.returncode, len(pngs), r.stderr[:100]))
    # boundary accepted: data ends exactly at EOF (pdata = size - 16, h = 8, w = 16)
    b2 = patch(blob, PD, ">I", size - 16)
    r, pngs, _ = export(b, d, b2)
    check("AC-2 %s: data ending exactly at the file end is accepted (no off-by-one)" % tag,
          clean(r) and r.returncode == 0 and len(pngs) == 1, "" if r is None else str(r.stderr[:100]))
    # the limit itself: 2048 per side works (file kept below 64 KiB by the 16-bit header), pixel-exact; 2048 x 1 too
    for w, h in ((2048, 16), (2048, 1), (1, 2048), (16, 2048)):
        blob, exp = icon_file(w, h, lambda x, y: (x ^ y) & 4, lambda x, y: (x + y) % 7 != 0)
        r, pngs, _ = export(b, d, blob)
        ok = clean(r) and r.returncode == 0 and len(pngs) == 1
        msg = pngcmp.diff(pngcmp.load_rgba(pngs[0]), exp) if ok else "exit/png"
        check("AC-2 %s: %dx%d (the documented limit) exported pixel-exact" % (tag, w, h),
              ok and msg is None, str(msg))
        for f in pngs:
            os.remove(f)
    # one past the limit with COMPLETE data: only the limit can reject it (not the extent check)
    for w, h in ((2049, 1), (1, 2049), (2049, 2)):
        blob, _ = icon_file(w, h)
        r, pngs, _ = export(b, d, blob)
        check("AC-2/6 %s: complete %dx%d icon (one past the 2048 limit) -> message naming the limit, exit 1, no PNG"
              % (tag, w, h), rejects(r, pngs) and b"2048" in r.stderr,
              "" if r is None else "exit %d, %d png, %r" % (r.returncode, len(pngs), r.stderr[:100]))
    # a bad icon does not stop the others: first icon broken, second still exported, exit 1
    two = [("icon", grid(16, 4, lambda x, y: x == y), grid(16, 4, lambda x, y: True)),
           ("icon", grid(16, 4, lambda x, y: x != y), grid(16, 4, lambda x, y: x < 8))]
    blob, exp = g.build(two)
    ib, _ = tables(blob)
    bad = patch(blob, ib + 22, ">H", 0)
    r, pngs, _ = export(b, d, bad)
    check("AC-6 %s: broken first icon -> message, exit 1, second icon still exported exactly" % tag,
          clean(r) and r.returncode == 1 and b"icon" in r.stderr and len(pngs) == 1
          and os.path.basename(pngs[0]) == "t_2_icon.png"
          and pngcmp.diff(pngcmp.load_rgba(pngs[0]), exp[1]) is None)
    for f in pngs:
        os.remove(f)


def policy_cases(b, tag, d):
    blob, exp = icon_file(16, 8)
    sub = os.path.join(d, "sym")
    os.makedirs(sub)
    p = os.path.join(sub, "t.rsc")
    open(p, "wb").write(blob)
    out = os.path.join(sub, "out")
    os.makedirs(out)
    victim = os.path.join(sub, "victim.txt")
    sentinel = b"DO NOT TOUCH\n"
    for kind in ("link to existing file", "dangling link", "link to directory"):
        target = os.path.join(out, "t_1_icon.png")
        if os.path.lexists(target):
            os.remove(target)
        open(victim, "wb").write(sentinel)
        if kind == "dangling link":
            vt = os.path.join(sub, "new_victim")
            if os.path.lexists(vt):
                os.remove(vt)
        else:
            vt = victim if kind == "link to existing file" else sub
        os.symlink(vt, target)
        r = run(b, ["-o", out, p], sub)
        untouched = open(victim, "rb").read() == sentinel and not os.path.exists(
            os.path.join(sub, "new_victim"))
        reg = os.path.isfile(target) and not os.path.islink(target)
        refused = r is not None and r.returncode != 0 and bool(r.stderr)
        ok_png = reg and pngcmp.diff(pngcmp.load_rgba(target), exp) is None
        check("AC-7 %s: %s at the output name: not followed, target untouched" % (tag, kind),
              clean(r) and untouched and (ok_png and r.returncode == 0 or refused),
              "" if r is None else "exit %d untouched=%s regular=%s" % (r.returncode, untouched, reg))
        if os.path.lexists(target):
            os.remove(target)
    # existing regular file is overwritten
    target = os.path.join(out, "t_1_icon.png")
    open(target, "wb").write(b"old")
    r = run(b, ["-o", out, p], sub)
    check("AC-7 %s: existing regular file is overwritten" % tag,
          clean(r) and r.returncode == 0 and pngcmp.diff(pngcmp.load_rgba(target), exp) is None)
    # the output name derives only from rsc name and object index
    sp = os.path.join(sub, "we ird..name.rsc")
    open(sp, "wb").write(blob)
    r = run(b, ["-o", out, sp], sub)
    check("AC-7 %s: file name from rsc stem and index only" % tag,
          clean(r) and sorted(os.listdir(out)) == ["t_1_icon.png", "we ird..name_1_icon.png"],
          str(sorted(os.listdir(out))))


def hook_cases(b, tag, d):
    blob, exp = icon_file(16, 8)
    p = os.path.join(d, "t.rsc")
    open(p, "wb").write(blob)
    for val in ("1", "yes", ""):
        out = os.path.join(d, "o_" + (val or "empty"))
        r = run(b, ["-o", out, p], d, env=dict(ENV, RSC2PNG_LIST=val))
        pngs = glob.glob(os.path.join(out, "*.png"))
        check("AC-7 %s: env RSC2PNG_LIST=%r no longer changes behaviour (PNG written, no listing)"
              % (tag, val), clean(r) and r.returncode == 0 and len(pngs) == 1
              and b"objects:" not in r.stdout)
    r = run(b, ["--list-objects", "-o", os.path.join(d, "ol"), p], d)
    check("AC-7 %s: hidden --list-objects lists '1 31' without writing a PNG" % tag,
          clean(r) and r.returncode == 0 and r.stdout.decode().split("\n")[:3] == ["objects: 1", "1 31", ""]
          and not glob.glob(os.path.join(d, "ol", "*.png")), "" if r is None else r.stdout.decode())
    r = run(b, ["--help"], d)
    check("AC-7 %s: --list-objects is not in the help text" % tag,
          r is not None and b"list-objects" not in r.stdout + r.stderr)


def skipped_types(b, tag, d):
    """Judgement support: G_IMAGE skipped -> note on stderr, exit 0, the icon is still exported."""
    blob, exp = g.mixed_three()
    r, pngs, _ = export(b, d, blob)
    check("T-0006 %s: mixed file: icons exported, G_IMAGE skipped with a note on stderr, exit 0" % tag,
          clean(r) and r.returncode == 0 and len(pngs) == 2 and b"skipped" in r.stderr
          and all(pngcmp.diff(pngcmp.load_rgba(p), e) is None
                  for p, e in zip(sorted(pngs), [exp[0], exp[2]])
                  ) if len(pngs) == 2 else False,
          "" if r is None else "exit %d, %d png" % (r.returncode, len(pngs)))
    for f in pngs:
        os.remove(f)


def real_cases(b, tag):
    files = sorted(f for f in glob.glob(os.path.join(ROOT, "rsrc", "**", "*"), recursive=True)
                   if f.lower().endswith(".rsc"))
    if not files:
        print("SKIPPED  %s: rsrc/ missing, real-file icon checks not run" % tag)
        SKIPPED.append(tag)
        return
    bad = []
    nicon = 0
    for f in files:
        data = open(f, "rb").read()
        h = struct.unpack(">18H", data[:36])
        obj_off, nobs = h[1], h[10]
        want = {}
        for i in range(nobs):
            o = obj_off + 24 * i
            if struct.unpack(">H", data[o + 6:o + 8])[0] & 0xFF == 31:
                sp = struct.unpack(">I", data[o + 12:o + 16])[0]
                w, hh = struct.unpack(">HH", data[sp + 22:sp + 26])
                want[i] = (w, hh)
        with tempfile.TemporaryDirectory() as d:
            r = run(b, ["-o", d, f], d)
            stem = os.path.splitext(os.path.basename(f))[0]
            got = {}
            for p in glob.glob(os.path.join(d, "*_icon.png")):
                n = os.path.basename(p)
                idx = int(n[len(stem) + 1:-len("_icon.png")])
                with open(p, "rb") as fh:
                    hdr = fh.read(24)
                got[idx] = struct.unpack(">II", hdr[16:24])
            if not clean(r) or got != want:
                bad.append((os.path.relpath(f, ROOT), len(want), len(got)))
            nicon += len(want)
    check("AC-1/2 %s: all %d G_ICON of %d real files exported, index and size (ib_wicon x ib_hicon) match "
          "the independent read" % (tag, nicon, len(files)), not bad, str(bad[:5]))


def main():
    present = [x for x in BINS if os.path.exists(x)]
    if len(present) != len(BINS):
        print("product binary missing")
        return 77
    for b in present:
        tag = os.path.basename(b)
        for fn in (pixel_cases, size_rule_cases, limit_cases, policy_cases, hook_cases, skipped_types):
            with tempfile.TemporaryDirectory() as d:
                fn(b, tag, d)
        real_cases(b, tag)
    print("%d failed" % len(FAILED) if FAILED else "all passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
