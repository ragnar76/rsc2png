"""T-0024 checks: the global output limits of SPEC.md section 5 (PNG_LIMIT, MAX_PIXELS) and the
free image cap FREEIMAGE_MAX.

  test_limits.py          cases on build/rsc2png and on scratch -D builds of src/ (release)
  test_limits.py --san    the same cases on build/rsc2png-san and scratch sanitizer builds
  test_limits.py --selftest   generator and oracle consistency, stub binaries must fail every case
  test_limits.py --mutants    deliberate bugs of src/ in scratch copies (never the tree), each
                              must make at least one case fail
Exit 0 all passed, 1 a case failed, 77 binary / compiler / PIL missing (reason = last line).

Every product call runs under a timeout (TIMEOUT s) in a fresh directory as `binary -o out t.rsc`.
All files come from generators (tests/rscgen_limits.py, rscgen_objs.py, rscgen_cicon.py) and the
expected PNG set is computed there, never from product output. PNGs are counted and their
content compared as a multiset of pixel digests (file names are not looked at). One limit
message means: exactly one non-blank stderr line, naming the limit. A run that stays within the
limit must exit 0 with an empty stderr.

Builds (scratch dir, removed afterwards, release or sanitizer as chosen):
  main  the product as built (PNG_LIMIT 10000, MAX_PIXELS 8388608, FREEIMAGE_MAX 4096)
  L3    -DPNG_LIMIT=3
  P192  -DMAX_PIXELS=192            (16x1 image = 16 px, 16x4 colour icon image = 64 px)
  P4M1  -DMAX_PIXELS=4194303        (one 2048x2048 image is one pixel too many)
  P4M   -DMAX_PIXELS=4194304        (one 2048x2048 image is exactly the limit)
Cases whose name ends in -mem run with a memory bound: the refused image is 16 MiB as RGBA, so a
product that allocates it before refusing it dies (sanitizer: max_allocation_size_mb=8; release:
RLIMIT_DATA 8 MiB, malloc fails).
"""
import collections
import concurrent.futures
import glob
import hashlib
import os
import re
import resource
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

try:
    from PIL import Image  # noqa: E402
except ImportError:  # pragma: no cover
    print("PIL missing")
    sys.exit(77)
import count_objects  # noqa: E402
import rscgen_cicon as gc  # noqa: E402
import rscgen_limits as gl  # noqa: E402
import rscgen_objs as ob  # noqa: E402

TIMEOUT = 120
SAN_TEXT = (b"Sanitizer", b"runtime error", b"==ERROR")
DEFS = {"main": [], "L3": ["-DPNG_LIMIT=3"], "P192": ["-DMAX_PIXELS=192"],
        "P4M1": ["-DMAX_PIXELS=4194303"], "P4M": ["-DMAX_PIXELS=4194304"]}
MSG_COUNT = "rsc2png: output limit of %d PNG files reached, remaining objects skipped"
MSG_PIX = "rsc2png: output limit MAX_PIXELS of %d pixels would be exceeded by"
MSG_FREE = "too many free images, the rest is skipped"
MEM_MB = 8


# ------------------------------------------------------------------ digests (the oracle side)

def canon_bytes(raw):
    """RGBA bytes with every fully transparent pixel as 0,0,0,0 (its colour does not count)."""
    if raw[3::4].count(255) == len(raw) // 4:
        return raw
    b = bytearray(raw)
    for i in range(0, len(b), 4):
        if b[i + 3] == 0:
            b[i:i + 3] = b"\0\0\0"
    return bytes(b)


def dg_grid(grid):
    return hashlib.sha256(canon_bytes(b"".join(bytes(px) for row in grid for px in row))).hexdigest()


def dg_raw(raw):
    return hashlib.sha256(canon_bytes(raw)).hexdigest()


_PAT = {}


def dg_pattern(p):
    if p not in _PAT:
        _PAT[p] = dg_grid(gl.grid(gl.pattern_word(p)))
    return _PAT[p]


_FREE = {}


def dg_free(k):
    if k not in _FREE:
        _FREE[k] = dg_grid(gl.grid(k))
    return _FREE[k]


_BIG = []


def dg_big():
    if not _BIG:
        _BIG.append(dg_raw(gl.expected_big()))
    return _BIG[0]


# ------------------------------------------------------------------ cases

class Case:
    """name, cfg (build tag), make() -> blob, expected Counter of digests (callable), rc0 (exit
    0 expected, else non-zero), msg (substring of the single stderr line, None = silent),
    mem (run with the memory bound)."""

    def __init__(self, name, cfg, make, expect, rc0, msg, mem=False):
        self.name, self.cfg, self.make, self.expect = name, cfg, make, expect
        self.rc0, self.msg, self.mem = rc0, msg, mem


def _cicon_objs():
    def ch(*spec):
        return ("cicon", gc.chain(list(spec)))
    return ch


def _cicon_expected(objs, n):
    """Digests of the first n PNGs in write order of a colour icon file (objects in order, the
    normal image of an entry before its selected image), palette gem (the product's default)."""
    order = []
    for o in objs:
        if o[0] == "icon":
            order.append(ob.icon_expected(o[1], o[2]))
        else:
            for e in o[1].entries:
                for _suffix, grid in e.expected(o[1].w, o[1].h, "gem"):
                    order.append(grid)
    return collections.Counter(dg_grid(x) for x in order[:n]), len(order)


def cases():
    cs = []
    A = cs.append

    def images(n, lim):
        """n G_IMAGE objects; the first min(n, lim) are exported."""
        k = min(n, lim)
        return lambda: collections.Counter(dg_pattern((i) % gl.NBB) for i in range(k))

    def img_blob(n):
        return lambda: gl.many_images(n)[0]

    # --- criterion 1: PNG_LIMIT (build L3) with N-1, N, N+1 images
    for n in (2, 3, 4, 7):
        over = n > 3
        A(Case("L3-images-%d" % n, "L3", img_blob(n), images(n, 3), not over,
               MSG_COUNT % 3 if over else None))
    # A4: default boundary 10000 / 10001 tiny images, well under MAX_PIXELS
    for n in (10000, 10001):
        over = n > 10000
        A(Case("default-images-%d" % n, "main", img_blob(n), images(n, 10000), not over,
               MSG_COUNT % 10000 if over else None))
    # the limit counts objects of every kind together: 2 image objects + 2 free images
    objs = [("image", [[1, 0] * 8], 16), ("image", [[0, 1] * 8], 16)]
    free = [([[1] * 16], 16), ([[0, 0, 1, 1] * 4], 16)]
    blob_mix = ob.build(objs, free)

    def mix(k):
        return collections.Counter(dg_grid(g) for g in blob_mix[1][:k])
    A(Case("L3-2-images-and-2-free-images", "L3", lambda: blob_mix[0], lambda: mix(3), False,
           MSG_COUNT % 3))
    # --- criterion 2: free image table
    for n in (4095, 4096, 4097, 4200):
        over = n > 4096
        A(Case("free-%d" % n, "main", (lambda n=n: gl.many_free(n)[0]),
               (lambda n=n: collections.Counter(dg_free(k) for k in range(min(n, 4096)))),
               not over, MSG_FREE if over else None))
    for n in (3, 4):
        over = n > 3
        A(Case("L3-free-%d" % n, "L3", (lambda n=n: gl.many_free(n)[0]),
               (lambda n=n: collections.Counter(dg_free(k) for k in range(min(n, 3)))),
               not over, MSG_COUNT % 3 if over else None))
    # --- criterion 5a: default MAX_PIXELS with 2048 x 2048 images
    big = {}

    def big_blob(c):
        if c not in big:
            big[c] = gl.many_big(c)
        return big[c]

    for c in (2, 3):
        over = c > 2
        A(Case("default-2048x2048-x%d" % c, "main", (lambda c=c: big_blob(c)),
               (lambda c=c: collections.Counter({dg_big(): min(c, 2)})), not over,
               MSG_PIX % 8388608 if over else None))
    # --- criterion 5b: lowered MAX_PIXELS = 192 (12 images of 16 px)
    for n in (11, 12, 13):
        over = n > 12
        A(Case("P192-images-%d" % n, "P192", img_blob(n), images(n, 12), not over,
               MSG_PIX % 192 if over else None))
    # --- criterion 5c: exactly the limit / one pixel more for one big image, refusal before allocation
    A(Case("P4M-one-2048x2048-exact", "P4M", lambda: big_blob(1),
           lambda: collections.Counter({dg_big(): 1}), True, None))
    A(Case("P4M1-one-2048x2048-refused-mem", "P4M1", lambda: big_blob(1),
           lambda: collections.Counter(), False, MSG_PIX % 4194303, mem=True))
    A(Case("P4M1-one-2048x2048-refused", "P4M1", lambda: big_blob(1),
           lambda: collections.Counter(), False, MSG_PIX % 4194303))
    # --- criterion 6: cut inside a colour icon chain
    ch = _cicon_objs()

    def cfile(entries2):
        objs = [ch(*entries2), ch(*entries2), gc.mono_icon()]
        return objs
    objs = cfile([(1, "distinct"), (2, "distinct")])
    exp3, total = _cicon_expected(objs, 3)
    assert total == 9
    for cfg, msg in (("L3", MSG_COUNT % 3), ("P192", MSG_PIX % 192)):
        A(Case("%s-cicon-cut-after-normal-of-entry-2" % cfg, cfg,
               (lambda o=objs: gc.build(o).blob), (lambda e=exp3: e), False, msg))
    # a chain whose images are exactly the limit: exit 0, silent
    objs_ex = [ch((1, "distinct"), (2, None))]
    exp_ex, tot_ex = _cicon_expected(objs_ex, 3)
    assert tot_ex == 3
    for cfg in ("L3", "P192"):
        A(Case("%s-cicon-exact-3-images" % cfg, cfg, (lambda o=objs_ex: gc.build(o).blob),
               (lambda e=exp_ex: e), True, None))
    # cut between normal and _sel of the FIRST entry (limit 3 -> use two objects, first has 1 image + sel)
    objs_b = [ch((1, "distinct")), ch((2, "distinct")), ch((3, "distinct"))]
    exp_b, tot_b = _cicon_expected(objs_b, 3)
    assert tot_b == 6
    # 2 images of object 1, then the normal image of object 2; its _sel image is cut
    for cfg, msg in (("L3", MSG_COUNT % 3), ("P192", MSG_PIX % 192)):
        A(Case("%s-cicon-cut-between-objects-normal-sel" % cfg, cfg,
               (lambda o=objs_b: gc.build(o).blob), (lambda e=exp_b: e), False, msg))
    return cs


# ------------------------------------------------------------------ running and judging

_SHA = {}


def collect(d):
    """Counter of canonical digests of every PNG below d, plus the number of files."""
    out = collections.Counter()
    files = glob.glob(os.path.join(d, "**", "*.png"), recursive=True)
    for q in files:
        with open(q, "rb") as f:
            blob = f.read()
        s = hashlib.sha256(blob).hexdigest()
        if s not in _SHA:
            try:
                im = Image.open(q)
                im.load()
                _SHA[s] = dg_raw(im.convert("RGBA").tobytes())
            except Exception as e:  # noqa: BLE001 - an unreadable PNG is a finding
                _SHA[s] = "unreadable:%s" % e
        out[_SHA[s]] += 1
    return out, len(files)


def run_case(binary, blob, san, mem):
    env = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1",
               ASAN_OPTIONS="detect_leaks=1")
    pre = None
    if mem and san:
        env["ASAN_OPTIONS"] += ":max_allocation_size_mb=%d" % MEM_MB
    elif mem:
        def pre():
            lim = MEM_MB * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_DATA, (lim, lim))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.rsc")
        with open(path, "wb") as f:
            f.write(blob)
        out = os.path.join(d, "out")
        try:
            p = subprocess.run([os.path.abspath(binary), "-o", out, path], cwd=d, env=env,
                               capture_output=True, timeout=TIMEOUT, preexec_fn=pre)
        except subprocess.TimeoutExpired:
            return dict(rc=None, err=b"", pngs=collections.Counter(), nfiles=0, timeout=True)
        pngs, nfiles = collect(d)
        return dict(rc=p.returncode, err=p.stderr, pngs=pngs, nfiles=nfiles, timeout=False)


def judge(case, r):
    """(ok, detail)."""
    if r["timeout"]:
        return False, "timeout after %d s" % TIMEOUT
    if r["rc"] < 0 or r["rc"] >= 128:
        return False, "killed by signal / exit status %d" % r["rc"]
    err = r["err"]
    if any(t in err for t in SAN_TEXT):
        return False, "sanitizer report: %r" % err[:200]
    if case.rc0 and r["rc"] != 0:
        return False, "exit %d, expected 0; stderr %r" % (r["rc"], err[:200])
    if not case.rc0 and r["rc"] == 0:
        return False, "exit 0, expected non-zero"
    lines = [x for x in err.decode("utf-8", "replace").splitlines() if x.strip()]
    if case.msg is None:
        if lines:
            return False, "unexpected stderr: %r" % lines[:2]
    elif len(lines) != 1 or case.msg not in lines[0]:
        return False, "expected exactly one line containing %r, got %d line(s): %r" % (
            case.msg, len(lines), lines[:2])
    want = case.expect()
    if r["nfiles"] != sum(want.values()):
        return False, "%d PNG files, expected %d" % (r["nfiles"], sum(want.values()))
    if r["pngs"] != want:
        extra = r["pngs"] - want
        missing = want - r["pngs"]
        return False, "PNG content differs: %d unexpected, %d missing" % (
            sum(extra.values()), sum(missing.values()))
    return True, ""


def compile_product(srcdir, out, defs=(), san=False):
    """Scratch build of srcdir/*.c. Returns None or a reason text."""
    cc = os.environ.get("CC", "gcc")
    try:
        cf = subprocess.run(["pkg-config", "--cflags", "libpng"], capture_output=True, text=True,
                            timeout=60).stdout.split()
        lf = subprocess.run(["pkg-config", "--libs", "libpng"], capture_output=True, text=True,
                            timeout=60).stdout.split()
        srcs = sorted(glob.glob(os.path.join(srcdir, "*.c")))
        san_flags = ["-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g"] if san else []
        p = subprocess.run([cc, "-std=c99", "-w"] + san_flags + list(defs) + cf + srcs +
                           ["-o", out] + lf, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "no compiler: %s" % e
    return None if p.returncode == 0 else "compile failed: %s" % p.stderr[-300:]


UNIT = [  # (name, w, h, expected rc, message substring or None): the budget of png_out_reserve
    ("unit-65536x65536-would-wrap-32-bit-product", 65536, 65536, -1, "MAX_PIXELS"),
    ("unit-8388607x8388607-refused", 0x7FFFFF, 0x7FFFFF, -1, "MAX_PIXELS"),
    ("unit-2048x4096-exactly-MAX_PIXELS-fits", 2048, 4096, 0, None),
    ("unit-2048x4097-one-row-too-many", 2048, 4097, -1, "MAX_PIXELS"),
    ("unit-4097x2048-one-column-too-many", 4097, 2048, -1, "MAX_PIXELS"),
]


def unit_checks(srcdir, tmp, san):
    """w*h cases of png_out_reserve on a driver linked with srcdir/png_out.c and outname.c.
    Returns [(name, ok, detail)]; the first entry is a build failure if any."""
    cc = os.environ.get("CC", "gcc")
    drv = os.path.join(tmp, "limits_driver")
    lf = subprocess.run(["pkg-config", "--libs", "libpng"], capture_output=True, text=True).stdout.split()
    cf = subprocess.run(["pkg-config", "--cflags", "libpng"], capture_output=True, text=True).stdout.split()
    srcs = [os.path.join(srcdir, "png_out.c"), os.path.join(srcdir, "outname.c")]
    flags = ["-fsanitize=address,undefined", "-g"] if san else []
    p = subprocess.run([cc, "-std=c99", "-w", "-I" + srcdir] + flags + cf + [os.path.join(HERE, "limits_driver.c")]
                       + srcs + ["-o", drv] + lf, capture_output=True, text=True)
    if p.returncode != 0:
        return [("unit-build", False, p.stderr[-200:])]
    out = []
    for name, w, h, rc, msg in UNIT:
        r = subprocess.run([drv, "reserve", str(w), str(h)], cwd=tmp, capture_output=True, text=True,
                           timeout=TIMEOUT)
        ok = r.stdout.strip() == "rc=%d" % rc and r.returncode == 0 and "Sanitizer" not in r.stderr
        lines = [x for x in r.stderr.splitlines() if x.strip()]
        ok = ok and (len(lines) == 1 and msg in lines[0] if msg else not lines)
        out.append((name, ok, "" if ok else "stdout %r stderr %r" % (r.stdout, r.stderr[:160])))
    return out


_BLOBS = {}


def blob_of(case):
    if case.name not in _BLOBS:
        _BLOBS[case.name] = case.make()
    return _BLOBS[case.name]


def suite(bins, cs, san, workers=4):
    """bins: {cfg: path}. Returns (npass, [(name, detail)])."""
    def one(c):
        r = run_case(bins[c.cfg], blob_of(c), san, c.mem)
        return c.name, judge(c, r)

    sel = [c for c in cs if c.cfg in bins]
    for c in sel:
        blob_of(c)  # generate on the main thread: the generators are not thread-safe caches
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, sel))
    fails = [(n, d) for n, (ok, d) in res if not ok]
    return len(res) - len(fails), fails


def report(label, npass, fails):
    for name, detail in fails[:8]:
        print("FAIL  %s %s: %s" % (label, name, detail))
    if len(fails) > 8:
        print("  ... %d more failures" % (len(fails) - 8))
    print("%s: %d pass, %d fail" % (label, npass, len(fails)))


def build_all(srcdir, tmp, tags, san, main_bin=None):
    bins = {}
    todo = [t for t in tags if not (t == "main" and main_bin)]
    if main_bin and "main" in tags:
        bins["main"] = main_bin

    def one(t):
        out = os.path.join(tmp, t)
        return t, out, compile_product(srcdir, out, DEFS[t], san)

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for t, out, err in ex.map(one, todo):
            if err:
                return None, "%s: %s" % (t, err)
            bins[t] = out
    return bins, None


# ------------------------------------------------------------------ mutants of src/ (scratch)

IMG_RES_OLD = """    if (png_out_reserve(path, im.w, im.h) != 0)
        return -1;
    /* w, h <= 2048 (checked), so w * h * 4 <= 16 MiB cannot overflow */
    rgba = malloc((size_t)im.w * im.h * 4u);
    if (rgba == NULL)
        return bad(src, "out of memory");
"""
IMG_RES_NEW = """    rgba = malloc((size_t)im.w * im.h * 4u);
    if (rgba == NULL)
        return bad(src, "out of memory");
    if (png_out_reserve(path, im.w, im.h) != 0) {
        free(rgba);
        return -1;
    }
"""
# (name, file, old, new, configs needed)
MUTANTS = [
    ("1 PNG_LIMIT off by one (one file too many)", "png_out.c",
     "if (png_written < (unsigned long)PNG_LIMIT &&", "if (png_written <= (unsigned long)PNG_LIMIT &&",
     ("main", "L3")),
    ("2 PNG_LIMIT removed", "png_out.c",
     "if (png_written < (unsigned long)PNG_LIMIT &&", "if (1 &&", ("main", "L3")),
    ("3 PNG_LIMIT one file too early", "png_out.c",
     "if (png_written < (unsigned long)PNG_LIMIT &&", "if (png_written + 1 < (unsigned long)PNG_LIMIT &&",
     ("main", "L3")),
    ("4 FREEIMAGE_MAX cap removed (message stays)", "freeimage.c",
     "        n = FREEIMAGE_MAX;\n", "", ("main",)),
    ("5 FREEIMAGE_MAX off by one (cap at 4097)", "freeimage.c",
     "        n = FREEIMAGE_MAX;\n", "        n = FREEIMAGE_MAX + 1;\n", ("main",)),
    ("6 FREEIMAGE_MAX exact table refused", "freeimage.c",
     "if (n > FREEIMAGE_MAX) {", "if (n >= FREEIMAGE_MAX) {", ("main",)),
    ("7 MAX_PIXELS exact fit refused (< instead of <=)", "png_out.c",
     "px <= (unsigned long long)MAX_PIXELS - pixels_written",
     "px < (unsigned long long)MAX_PIXELS - pixels_written", ("main", "P192", "P4M", "L3")),
    ("8 MAX_PIXELS one pixel too many allowed", "png_out.c",
     "px <= (unsigned long long)MAX_PIXELS - pixels_written",
     "px <= (unsigned long long)MAX_PIXELS - pixels_written + 1", ("main", "P4M1", "P192")),
    ("9 pixel sum never accumulated", "png_out.c",
     "        pixels_written += (unsigned long long)w * h;\n", "", ("main", "P192")),
    ("10 limit checked after the allocation (image.c)", "image.c",
     IMG_RES_OLD, IMG_RES_NEW, ("P4M1",)),
    ("12 pixel product in 32 bits (overflow in w*h)", "png_out.c",
     "    unsigned long long px = (unsigned long long)w * h;", "    unsigned long long px = (unsigned)(w * h);",
     ("main",)),
    ("11 limit checked after the allocation (image.c), sanitizer build", "image.c",
     IMG_RES_OLD, IMG_RES_NEW, ("P4M1",), True),
]


def mutants():
    if not shutil.which(os.environ.get("CC", "gcc")) or not shutil.which("pkg-config"):
        print("no C compiler or pkg-config for the scratch builds")
        return 77
    cs = cases()
    tmp = tempfile.mkdtemp(prefix="limmut")
    bad = 0
    try:
        jobs = [("0 control (unmutated copy)", None, None, None, tuple(DEFS))] + MUTANTS

        def one(job):
            name, fn, old, new, cfgs = job[:5]
            san = len(job) > 5 and job[5]
            safe = re.sub(r"\W+", "_", name)
            sd = os.path.join(tmp, safe, "src")
            shutil.copytree(os.path.join(ROOT, "src"), sd)
            if fn:
                p = os.path.join(sd, fn)
                with open(p) as f:
                    text = f.read()
                if text.count(old) != 1:
                    return name, "PATCH-NOT-APPLIED (%d matches of %r)" % (text.count(old), old[:50]), None
                with open(p, "w") as f:
                    f.write(text.replace(old, new))
            bins, err = build_all(sd, os.path.join(tmp, safe), cfgs, san)
            if err:
                return name, "BUILD " + err, None
            npass, fails = suite(bins, cs, san, workers=3)
            for un, ok, detail in unit_checks(sd, os.path.join(tmp, safe), san):
                npass += 1 if ok else 0
                if not ok:
                    fails.append((un, detail))
            return name, None, (npass, fails)

        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res = list(ex.map(one, jobs))
        for name, err, out in res:
            if err:
                print("FAIL  mutant %s: %s" % (name, err))
                bad += 1
                continue
            npass, fails = out
            if name.startswith("0 "):
                ok = not fails
                print("%s  %s: %d pass, %d fail%s" % ("PASS" if ok else "FAIL", name, npass,
                                                     len(fails), "" if ok else " first: %s" % (fails[:2],)))
            else:
                ok = len(fails) > 0
                print("%s  mutant %s is caught by %d case(s), first: %s (%s)" % (
                    "PASS" if ok else "FAIL", name, len(fails), fails[0][0] if fails else "-",
                    fails[0][1][:110] if fails else ""))
            bad += 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d mutant check failure(s)" % bad if bad else "mutants passed")
    return 1 if bad else 0


# ------------------------------------------------------------------ self-test

def _script(d, name, body):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write("#!/bin/sh\n" + body + "\n")
    os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    return p


STUBS = {
    "exit0": "exit 0",
    "segv": "kill -SEGV $$",
    "silent-fail": "exit 1",
    "msg-fail": "echo 'rsc2png: error' >&2; exit 1",
    "sanitizer-text": "echo '==1==ERROR: AddressSanitizer: x' >&2; exit 1",
}


def selftest():
    global TIMEOUT
    bad = 0

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + str(detail)))
        bad += 0 if ok else 1

    cs = cases()
    names = [c.name for c in cs]
    check("case names are unique", len(set(names)) == len(names))
    check("%d cases" % len(cs), len(cs) >= 25)
    check("the 256 image patterns give 256 distinct PNG contents",
          len({dg_pattern(p) for p in range(256)}) == 256)
    check("4096 free images give 4096 distinct PNG contents", len({dg_free(k) for k in range(4096)}) == 4096)
    # the generator's files against the independent counter (the cap and the 4097th entry)
    for n in (3, 4, 10001):
        blob, pats = gl.many_images(n)
        try:
            tot = count_objects.count_png(blob)["total"]
        except count_objects.CountError as e:
            tot = "CountError %s" % e
        check("many_images(%d): count_png total %s equals the generator's %d" % (n, tot, len(pats)),
              tot == len(pats))
    for n in (4096, 4097):
        blob, words = gl.many_free(n)
        try:
            tot = count_objects.count_png(blob)["total"]
        except count_objects.CountError as e:
            tot = "CountError %s" % e
        check("many_free(%d): count_png total %s equals min(n, 4096)" % (n, tot), tot == min(n, 4096))
    # header rules: every 16-bit offset below 64 KB, object table start below 64 KB, end beyond
    blob, _ = gl.many_images(10001)
    w = [int.from_bytes(blob[2 * i:2 * i + 2], "big") for i in range(18)]
    check("many_images(10001): offsets (object %d, bitblk %d, imdata %d, trindex %d) below 64 KB, "
          "file %d bytes, rssize %d truncated" % (w[1], w[4], w[7], w[9], len(blob), w[17]),
          max(w[1], w[4], w[7], w[9]) < 65536 and len(blob) > 65535 and w[17] == len(blob) & 0xFFFF)
    blob, _ = gl.many_free(4097)
    w = [int.from_bytes(blob[2 * i:2 * i + 2], "big") for i in range(18)]
    check("many_free(4097): offsets (bitblk %d, imdata %d, frimg %d) below 64 KB, file %d bytes" % (
        w[4], w[7], w[8], len(blob)), max(w[4], w[7], w[8]) < 65536 and len(blob) > 65535)
    # an expected count is not taken from a product: expectation sums equal the object counts
    for c in cs:
        if c.name.startswith("default-images-"):
            n = int(c.name.rsplit("-", 1)[1])
            check("%s expects %d PNGs" % (c.name, min(n, 10000)), sum(c.expect().values()) == min(n, 10000))
    # stub binaries fail every case
    with tempfile.TemporaryDirectory() as d:
        TIMEOUT = 60
        for sname, body in STUBS.items():
            p = _script(d, "stub-" + sname, body)
            bins = {t: p for t in DEFS}
            _, fl = suite(bins, cs, False)
            check("stub %s: every one of %d cases fails (%d did)" % (sname, len(cs), len(fl)),
                  len(fl) == len(cs), [n for n in names if n not in {f[0] for f in fl}][:5])
        # a stub that copies the exact expected set but exits 0 silently when the limit is hit
        hang = _script(d, "stub-hang", "exec sleep 30")
        TIMEOUT = 2
        one = [c for c in cs if c.name == "L3-images-4"]
        _, fl = suite({"L3": hang}, one, False)
        check("stub hang is failed by the timeout", len(fl) == 1 and "timeout" in fl[0][1], fl)
        TIMEOUT = 120
    print("%d selftest failure(s)" % bad if bad else "selftest passed")
    return 1 if bad else 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--mutants" in argv:
        return mutants()
    san = "--san" in argv
    if [a for a in argv if a != "--san"]:
        print("usage: test_limits.py [--san] | --selftest | --mutants")
        return 2
    main_bin = os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")
    if not os.path.exists(main_bin):
        print("binary missing: %s" % main_bin)
        return 77
    if not shutil.which(os.environ.get("CC", "gcc")) or not shutil.which("pkg-config"):
        print("no C compiler or pkg-config for the scratch builds")
        return 77
    tmp = tempfile.mkdtemp(prefix="limscratch")
    try:
        bins, err = build_all(os.path.join(ROOT, "src"), tmp, tuple(DEFS), san, main_bin)
        if err:
            print("scratch build failed, limit cases not run")
            print(err.splitlines()[0])
            return 1
        npass, fails = suite(bins, cases(), san)
        for name, ok, detail in unit_checks(os.path.join(ROOT, "src"), tmp, san):
            npass += 1 if ok else 0
            if not ok:
                fails.append((name, detail))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    report("limits%s" % (" (sanitizer)" if san else ""), npass, fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
