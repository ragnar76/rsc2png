"""T-0006 checks: mono G_ICON limits (AC-2, AC-6 of the ticket) and output file policy (symlink).

Run: python3 -I tests/test_icon.py   (exit 1 on any FAIL, 77 if the binaries are missing)
Expected pixels come from tests/rscgen.py, independent of the product.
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
import rscgen  # noqa: E402

BINS = [os.path.join(ROOT, "build", b) for b in ("rsc2png", "rsc2png-san")]
FAILED = []
IB = 36 + 2 * 24  # offset of the ICONBLK in rscgen.mono_icon_rsc output


def check(name, ok, detail=""):
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else " (%s)" % detail))
    if not ok:
        FAILED.append(name)


def run(b, args, cwd):
    env = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    try:
        return subprocess.run([b] + args, cwd=cwd, env=env, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return None


def clean_fail(r):
    return (r is not None and r.returncode == 1 and bool(r.stderr)
            and b"Sanitizer" not in r.stderr and b"runtime error" not in r.stderr)


def patch(blob, off, fmt, val):
    b = bytearray(blob)
    struct.pack_into(fmt, b, off, val)
    return bytes(b)


def pngs_of(out):
    return sorted(glob.glob(os.path.join(out, "*.png")))


def limits(b, d, tag):
    blob, exp = rscgen.mono_icon_rsc(rscgen.checker(16, 4), rscgen.full(16, 4))
    size = len(blob)
    cases = [
        ("width 0", patch(blob, IB + 22, ">H", 0)),
        ("height 0", patch(blob, IB + 24, ">H", 0)),
        ("width 2049 (over limit)", patch(blob, IB + 22, ">H", 2049)),
        ("height 2049 (over limit)", patch(blob, IB + 24, ">H", 2049)),
        ("width 65535", patch(blob, IB + 22, ">H", 0xFFFF)),
        ("height 65535", patch(blob, IB + 24, ">H", 0xFFFF)),
        ("pdata beyond file", patch(blob, IB + 4, ">I", size)),
        ("pdata 0xFFFFFFFF (wrap)", patch(blob, IB + 4, ">I", 0xFFFFFFFF)),
        ("pdata straddles EOF by 1", patch(blob, IB + 4, ">I", size - 7)),
        ("pmask beyond file", patch(blob, IB + 0, ">I", size)),
        ("pmask 0xFFFFFFFF (wrap)", patch(blob, IB + 0, ">I", 0xFFFFFFFF)),
        ("pmask straddles EOF by 1", patch(blob, IB + 0, ">I", size - 7)),
        ("height 200 makes data run past EOF", patch(blob, IB + 24, ">H", 200)),
        ("ob_spec at EOF-10 (ICONBLK cut)", patch(blob, 36 + 24 + 12, ">I", size - 10)),
    ]
    for name, data in cases:
        p = os.path.join(d, "l.rsc")
        open(p, "wb").write(data)
        out = os.path.join(d, "lo")
        for f in glob.glob(os.path.join(out, "*")):
            os.unlink(f)
        r = run(b, ["-o", out, p], d)
        check("T-0006 %s: %s -> message, exit 1, no PNG" % (tag, name),
              clean_fail(r) and not pngs_of(out),
              "" if r is None else "exit %d, %d png, %r" % (r.returncode, len(pngs_of(out)), r.stderr[:80]))
    # exactly at the limit must still work: 2048 x 1 with a matching file
    w, h = 2048, 1
    blob2, exp2 = rscgen.mono_icon_rsc(rscgen.checker(w, h), rscgen.full(w, h))
    p = os.path.join(d, "max.rsc")
    open(p, "wb").write(blob2)
    out = os.path.join(d, "maxo")
    r = run(b, ["-o", out, p], d)
    g = pngs_of(out)
    check("T-0006 %s: 2048x1 icon (at the limit) exported pixel-exact" % tag,
          r is not None and r.returncode == 0 and len(g) == 1 and pngcmp.diff(pngcmp.load_rgba(g[0]), exp2) is None)
    # odd width (21 px, stride 4 bytes) with padding bits set in data and mask
    w, h = 21, 3
    data, mask = rscgen.checker(w, h), [[1 if (x * 3 + y) % 4 else 0 for x in range(w)] for y in range(h)]
    blob3, exp3 = rscgen.mono_icon_rsc(data, mask)
    b3 = bytearray(blob3)
    # set every padding bit (x >= 21) in data and mask rows to 1: must not show up
    pm = struct.unpack_from(">I", b3, IB)[0]
    pd = struct.unpack_from(">I", b3, IB + 4)[0]
    for base in (pm, pd):
        for y in range(h):
            row = base + y * 4
            b3[row + 2] |= 0x07
            b3[row + 3] |= 0xFF
    p = os.path.join(d, "odd.rsc")
    open(p, "wb").write(bytes(b3))
    out = os.path.join(d, "oddo")
    r = run(b, ["-o", out, p], d)
    g = pngs_of(out)
    check("T-0006 %s: 21x3 icon, padding bits ignored, size from ib_wicon/ib_hicon" % tag,
          r is not None and r.returncode == 0 and len(g) == 1 and pngcmp.diff(pngcmp.load_rgba(g[0]), exp3) is None,
          "" if not g else str(pngcmp.diff(pngcmp.load_rgba(g[0]), exp3)))
    # ob_width/ob_height and ib_char ignored: set to nonsense
    blob4, exp4 = rscgen.mono_icon_rsc(rscgen.checker(16, 4), rscgen.checker(16, 4))
    b4 = bytearray(blob4)
    struct.pack_into(">HH", b4, 36 + 24 + 20, 99, 77)       # ob_width, ob_height of the icon
    struct.pack_into(">H", b4, IB + 12, 0xFFFF)             # ib_char
    struct.pack_into(">HH", b4, IB + 18, 5, 6)              # ib_xicon, ib_yicon
    struct.pack_into(">I", b4, IB + 8, 0xFFFFFFF0)          # ib_ptext (must not be dereferenced)
    p = os.path.join(d, "ign.rsc")
    open(p, "wb").write(bytes(b4))
    out = os.path.join(d, "igno")
    r = run(b, ["-o", out, p], d)
    g = pngs_of(out)
    check("T-0006 %s: ob_width/ob_height, ib_char, xicon/yicon, ptext ignored" % tag,
          r is not None and r.returncode == 0 and len(g) == 1 and pngcmp.diff(pngcmp.load_rgba(g[0]), exp4) is None,
          "" if r is None else r.stderr.decode()[:100])


def symlinks(b, d, tag):
    blob, exp = rscgen.mono_icon_rsc(rscgen.checker(16, 4), rscgen.checker(16, 4))
    p = os.path.join(d, "s.rsc")
    open(p, "wb").write(blob)
    probe = os.path.join(d, "probe")
    r = run(b, ["-o", probe, p], d)
    g = pngs_of(probe)
    if r is None or r.returncode != 0 or len(g) != 1:
        check("T-0006 %s: symlink probe run" % tag, False)
        return
    name = os.path.basename(g[0])
    # 1. link to an existing victim file
    out = os.path.join(d, "o1")
    os.makedirs(out)
    victim = os.path.join(d, "victim.txt")
    open(victim, "wb").write(b"precious")
    os.symlink(victim, os.path.join(out, name))
    r = run(b, ["-o", out, p], d)
    t = os.path.join(out, name)
    check("T-0006 %s: symlink at output name: target file untouched" % tag,
          open(victim, "rb").read() == b"precious", "victim changed")
    check("T-0006 %s: symlink at output name: replaced by a regular PNG, exit 0" % tag,
          r is not None and r.returncode == 0 and not os.path.islink(t) and os.path.isfile(t)
          and pngcmp.diff(pngcmp.load_rgba(t), exp) is None)
    # 2. dangling link: target must not be created
    out = os.path.join(d, "o2")
    os.makedirs(out)
    ghost = os.path.join(d, "ghost.png")
    os.symlink(ghost, os.path.join(out, name))
    r = run(b, ["-o", out, p], d)
    t = os.path.join(out, name)
    check("T-0006 %s: dangling symlink: target not created, link replaced" % tag,
          not os.path.exists(ghost) and r is not None and r.returncode == 0 and not os.path.islink(t)
          and os.path.isfile(t))
    # 3. link to a directory
    out = os.path.join(d, "o3")
    os.makedirs(out)
    vdir = os.path.join(d, "vdir")
    os.makedirs(vdir)
    os.symlink(vdir, os.path.join(out, name))
    r = run(b, ["-o", out, p], d)
    t = os.path.join(out, name)
    check("T-0020 %s: symlink to a directory: exit 0, link replaced by regular PNG, directory stays empty" % tag,
          r is not None and r.returncode == 0 and os.listdir(vdir) == []
          and not os.path.islink(t) and os.path.isfile(t)
          and pngcmp.diff(pngcmp.load_rgba(t), exp) is None
          and b"Sanitizer" not in r.stderr, "" if r is None else "rc=%d" % r.returncode)
    # 4. existing regular file is overwritten
    out = os.path.join(d, "o4")
    os.makedirs(out)
    open(os.path.join(out, name), "wb").write(b"old" * 1000)
    r = run(b, ["-o", out, p], d)
    t = os.path.join(out, name)
    check("T-0006 %s: existing regular file overwritten" % tag,
          r is not None and r.returncode == 0 and pngcmp.diff(pngcmp.load_rgba(t), exp) is None)
    # 5. hard link: documented limit, written through (shared inode overwritten in place)
    out = os.path.join(d, "o5")
    os.makedirs(out)
    other = os.path.join(d, "other_name")
    open(other, "wb").write(b"known content" * 10)
    t = os.path.join(out, name)
    os.link(other, t)
    ino = os.stat(other).st_ino
    r = run(b, ["-o", out, p], d)
    so, st = os.stat(other), os.stat(t)
    check("T-0020 %s: hard link at output name: written through, same valid PNG under both names" % tag,
          r is not None and r.returncode == 0 and so.st_ino == st.st_ino == ino
          and so.st_nlink == 2 and st.st_nlink == 2
          and not os.path.islink(t) and open(other, "rb").read() == open(t, "rb").read()
          and pngcmp.diff(pngcmp.load_rgba(other), exp) is None
          and pngcmp.diff(pngcmp.load_rgba(t), exp) is None,
          "" if r is None else "rc=%d nlink=%d" % (r.returncode, st.st_nlink))
    # 6. -o directory is itself a symlink: followed, files land in the target
    real = os.path.join(d, "realdir")
    os.makedirs(real)
    lnk = os.path.join(d, "outlink")
    os.symlink(real, lnk)
    r = run(b, ["-o", lnk, p], d)
    g = pngs_of(real)
    check("T-0020 %s: symlinked -o directory: PNG in link target, link still a symlink" % tag,
          r is not None and r.returncode == 0 and os.path.islink(lnk)
          and os.readlink(lnk) == real and len(g) == 1 and os.path.basename(g[0]) == name
          and pngcmp.diff(pngcmp.load_rgba(g[0]), exp) is None,
          "" if r is None else "rc=%d files=%r" % (r.returncode, g))


def main():
    present = [b for b in BINS if os.path.exists(b)]
    if not present:
        print("product binary missing: build/rsc2png not built")
        return 77
    for b in present:
        tag = os.path.basename(b)
        with tempfile.TemporaryDirectory() as d:
            limits(b, d, tag)
        with tempfile.TemporaryDirectory() as d:
            symlinks(b, d, tag)
    print("%d failed" % len(FAILED) if FAILED else "all passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
