"""T-0003 checks: PNG writer and name builder via tests/png_out_driver.c.
Exit 0 all passed, 1 a check failed. Output: one PASS/FAIL line per check."""
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pngcmp  # noqa: E402
from PIL import Image  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else ": " + detail))
    if not ok:
        FAILED.append(name)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build(tmp):
    pc = sh(["pkg-config", "--cflags", "--libs", "libpng"]).stdout.split()
    srcs = [os.path.join(ROOT, "src", n) for n in ("png_out.c", "outname.c")]
    drv = os.path.join(HERE, "png_out_driver.c")
    out = {}
    for tag, cc, extra in (("plain", "gcc", []),
                           ("asan", "gcc", ["-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-g"]),
                           ("clang", "clang", ["-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-g"])):
        exe = os.path.join(tmp, "drv-" + tag)
        r = sh([cc, "-std=c99", "-Wall", "-Wextra", "-Wpedantic", "-Werror"] + extra + [drv] + srcs + ["-o", exe] + pc)
        check("build driver (%s, -std=c99 -Wall -Wextra -Wpedantic -Werror)" % tag, r.returncode == 0, r.stderr)
        out[tag] = exe
    return out


def roundtrip(exe, tmp, w, h, rng, label):
    raw = bytes(rng.randrange(256) for _ in range(w * h * 4))
    rawp = os.path.join(tmp, "raw.bin")
    pngp = os.path.join(tmp, "o.png")
    open(rawp, "wb").write(raw)
    r = sh([exe, "write", pngp, str(w), str(h), rawp])
    if r.returncode != 0:
        check(label, False, "rc=%d %s" % (r.returncode, r.stderr))
        return
    im = Image.open(pngp)
    ok_mode = im.mode == "RGBA" and im.size == (w, h) and im.info.get("interlace", 0) == 0
    same_raw = im.tobytes() == raw   # includes colour of alpha=0 pixels
    grid = [[tuple(raw[(y * w + x) * 4:(y * w + x) * 4 + 4]) for x in range(w)] for y in range(h)]
    d = pngcmp.diff(pngcmp.load_rgba(pngp), grid)
    check(label, ok_mode and same_raw and d is None,
          "mode=%s size=%s raw_equal=%s diff=%s stderr=%s" % (im.mode, im.size, same_raw, d, r.stderr))
    # negative control: the comparison must notice a changed byte
    bad = bytearray(raw)
    bad[-1] ^= 1
    open(rawp, "wb").write(bad)
    sh([exe, "write", pngp, str(w), str(h), rawp])
    check(label + " [control: changed byte is detected]", Image.open(pngp).tobytes() != raw)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        exes = build(tmp)
        if FAILED:
            return 1
        rng = random.Random(3)
        for tag in ("plain", "asan", "clang"):
            e = exes[tag]
            for (w, h) in ((1, 1), (16, 4), (33, 17), (200, 3), (3, 200)):
                roundtrip(e, tmp, w, h, rng, "AC1 round trip %dx%d random RGBA (%s)" % (w, h, tag))

        # AC-2 failure handling
        for tag in ("plain", "asan", "clang"):
            e = exes[tag]
            rawp = os.path.join(tmp, "r.bin")
            open(rawp, "wb").write(bytes(16 * 16 * 4))
            nd = os.path.join(tmp, "nodir", "x.png")
            r = sh([e, "write", nd, "16", "16", rawp])
            check("AC2 nonexistent dir: error, message, no crash (%s)" % tag,
                  r.returncode == 1 and "x.png" in r.stderr and not os.path.exists(os.path.dirname(nd)), "%d %s" % (r.returncode, r.stderr))
            ro = os.path.join(tmp, "ro-" + tag)
            os.mkdir(ro)
            os.chmod(ro, 0o555)
            if os.geteuid() == 0:
                print("SKIP  read-only dir (running as root)")
            else:
                r = sh([e, "write", os.path.join(ro, "x.png"), "16", "16", rawp])
                check("AC2 read-only dir: error, message, no file (%s)" % tag,
                      r.returncode == 1 and "cannot" in r.stderr and os.listdir(ro) == [], "%d %s" % (r.returncode, r.stderr))
            os.chmod(ro, 0o755)
            if os.path.exists("/dev/full"):
                big = os.path.join(tmp, "big.bin")
                open(big, "wb").write(os.urandom(300 * 300 * 4))
                r = sh([e, "write", "/dev/full", "300", "300", big])
                check("AC2 /dev/full (large image): error, message, no crash (%s)" % tag,
                      r.returncode == 1 and "/dev/full" in r.stderr and "ERROR: " not in r.stderr and "runtime error" not in r.stderr,
                      "%d %s" % (r.returncode, r.stderr))
                one = os.path.join(tmp, "one.bin")
                open(one, "wb").write(bytes(4))
                r = sh([e, "write", "/dev/full", "1", "1", one])
                check("AC2 /dev/full (tiny image, error only at flush/close) (%s)" % tag,
                      r.returncode == 1 and "/dev/full" in r.stderr, "%d %s" % (r.returncode, r.stderr))
                check("AC2 /dev/full still exists as device after failure", os.path.exists("/dev/full") and not os.path.isfile("/dev/full"))
            # partial regular file: write into a size-limited file (RLIMIT_FSIZE) so the failure is mid-write on a regular file
            lim = os.path.join(tmp, "lim-" + tag)
            os.mkdir(lim)
            big = os.path.join(tmp, "big2.bin")
            open(big, "wb").write(os.urandom(300 * 300 * 4))
            r = sh(["sh", "-c", "trap '' XFSZ; ulimit -f 1; exec \"$0\" \"$@\"", e, "write", os.path.join(lim, "p.png"), "300", "300", big])
            check("AC2 regular file, write fails mid-way (RLIMIT_FSIZE 512 bytes): error, partial file removed (%s)" % tag,
                  r.returncode == 1 and "p.png" in r.stderr and os.listdir(lim) == [], "%d %s %s" % (r.returncode, r.stderr, os.listdir(lim)))
        # name builder
        e = exes["asan"]
        T = lambda size, path, idx, typ: sh([e, "name", str(size), path, str(idx), typ])
        cases = [
            ("dir/icons.rsc", 12, "cicon_8bit", "icons_12_cicon_8bit.png"),
            ("ICONS.RSC", 12, "cicon_8bit", "ICONS_12_cicon_8bit.png"),
            ("a.b.rsc", 0, "icon", "a.b_0_icon.png"),
            ("dir/icons.rsc", 12, "cicon_8bit_sel", "icons_12_cicon_8bit_sel.png"),
            ("dir/icons.rsc", 12, "cicon_32bit", "icons_12_cicon_32bit.png"),
            ("dir/icons.rsc", 3, "freeimage", "icons_3_freeimage.png"),
            ("dir/icons.rsc", 0, "icon", "icons_0_icon.png"),
            ("dir/icons.rsc", 1, "image", "icons_1_image.png"),
            ("dir/icons.rsc", 12, "cicon_32bit_sel", "icons_12_cicon_32bit_sel.png"),
            ("C:\\x\\icons.rsc", 5, "icon", "icons_5_icon.png"),
            ("a/b.c/icons", 5, "icon", "icons_5_icon.png"),
            ("/abs/path/icons.rsc", 4294967295, "image", "icons_4294967295_image.png"),
            (".rsc", 1, "icon", ".rsc_1_icon.png"),
        ]
        for path, idx, typ, want in cases:
            r = T(256, path, idx, typ)
            check("AC3/6 name %r %d %s -> %s" % (path, idx, typ, want),
                  r.returncode == 0 and r.stdout.strip() == "rc=0 name=[%s]" % want, r.stdout + r.stderr)
        for n in list(range(1, 9)) + [16, 24, 32]:
            for suf in ("", "_sel"):
                typ = "cicon_%dbit%s" % (n, suf)
                r = T(256, "dir/icons.rsc", 7, typ)
                check("AC6 family cicon_<N>bit%s N=%d" % (suf, n),
                      r.stdout.strip() == "rc=0 name=[icons_7_%s.png]" % typ, r.stdout + r.stderr)
        # buffer size: exact fit passes, one short rejected, never overrun, no truncated name
        for path, idx, typ in (("dir/icons.rsc", 12, "cicon_32bit_sel"), ("a.b.rsc", 0, "icon")):
            full = T(256, path, idx, typ).stdout.strip()[len("rc=0 name=["):-1]
            need = len(full) + 1
            r = T(need, path, idx, typ)
            check("AC3 buffer exactly %d fits (%s)" % (need, full), r.returncode == 0 and full in r.stdout, r.stdout)
            for s in range(0, need):
                r = T(s, path, idx, typ)
                ok = r.returncode == 1 and "OVERRUN" not in r.stdout and "too long" in r.stderr and \
                    (s == 0 or r.stdout.strip() == "rc=-1 name=[]")
                if not ok:
                    check("AC3 buffer size %d (< %d) rejected with message, buf empty, no overrun" % (s, need), False, r.stdout + r.stderr)
                    break
            else:
                check("AC3 every buffer size 0..%d rejected with message, buf empty, no overrun, no truncation (%s)" % (need - 1, full), True)
        # empty / missing parts
        for path, typ in (("", "icon"), ("dir/", "icon"), ("dir/x.rsc", "")):
            r = T(64, path, 1, typ)
            check("AC3 empty name/type %r/%r rejected" % (path, typ), r.returncode == 1 and r.stderr != "" and "rc=-1 name=[]" in r.stdout, r.stdout + r.stderr)
        # very long stem
        r = T(64, "x" * 100000 + ".rsc", 1, "icon")
        check("AC3 100000-char stem rejected, no crash", r.returncode == 1 and "too long" in r.stderr, r.stdout + r.stderr)
    print("%d failed" % len(FAILED) if FAILED else "all passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
