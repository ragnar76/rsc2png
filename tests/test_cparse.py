"""T-0031: permanent parser test of the CICONBLK / CICON chain through the hidden option
`--list-objects` (SPEC.md section 5, T-0010). Derived from .incipit/evidence/T-0010-driver.py.

  test_cparse.py [--binary PATH]... [--san] [--list]
  test_cparse.py --selftest        mutants of a scratch copy of src/cicon.c, stub binaries

Exit 0 all passed, 1 a case failed, 77 product binary missing.

Expected entry counts, plane counts and data/mask/selected extents are computed from the
generator layout of tests/rscgen_cicon.py (entry_off, mono_len), never from product output.
Listing format of the product (checked by parse()):
    objects: N / "idx type" lines; after each G_CICON line one indented line
    "  cicon WxH entries N", then per entry
    "  entry K planes P ok|defect data off+len mask off+len sel none|sel data off+len mask off+len".
Exit 1 if an object was skipped or an entry is defective.

Every product call runs under a 10 s timeout; a timeout, a signal, an exit code above 127 or
any sanitizer / "runtime error" text on stderr FAILS the case. --san runs the same cases on
build/rsc2png-san (the binary tests/test_cicon.py --san uses: -fsanitize=address,undefined).

Scope against the other stages (one line each):
  test_cicon.py (T-0009)   export outputs (PNG pixels) of G_CICON; this test only the parse listing
  T-0028                   command-line option tests; this test uses only the hidden --list-objects
  T-0030                   palette tables; this test has no pixels and no palette
  T-0015/T-0016            real files and golden PNGs of rsrc/; this test is synthetic and needs no rsrc/
"""
import concurrent.futures
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rscgen_cicon as g  # noqa: E402

TIMEOUT = 10


def run(binary, blob):
    """(rc, stdout, stderr); rc None on timeout."""
    binary = os.path.abspath(binary)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.rsc")
        with open(p, "wb") as f:
            f.write(blob)
        try:
            r = subprocess.run([binary, "--list-objects", p], capture_output=True, timeout=TIMEOUT, cwd=d)
        except subprocess.TimeoutExpired:
            return None, "", "TIMEOUT"
        return r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")


def san_bad(err, rc):
    """Timeout, signal (negative), shell style signal exit (> 127) or sanitizer text."""
    return rc is None or rc < 0 or rc > 127 or "Sanitizer" in err or "runtime error" in err


def parse(out):
    """[(w, h, count, [(planes, ok, data_off, data_len, mask_off, mask_len, sel or None)])]"""
    objs, cur = [], None
    for ln in out.splitlines():
        m = re.match(r"  cicon (\d+)x(\d+) entries (\d+)$", ln)
        if m:
            cur = (int(m[1]), int(m[2]), int(m[3]), [])
            objs.append(cur)
            continue
        m = re.match(r"  entry (\d+) planes (\d+) (ok|defect) data (\d+)\+(\d+) mask (\d+)\+(\d+) "
                     r"(sel none|sel data (\d+)\+(\d+) mask (\d+)\+(\d+))$", ln)
        if m and cur is not None:
            sel = None if m[8] == "sel none" else tuple(int(m[i]) for i in (9, 10, 11, 12))
            cur[3].append((int(m[2]), m[3] == "ok", int(m[4]), int(m[5]), int(m[6]), int(m[7]), sel))
    return objs


def expect(cf):
    """Listing computed from the generator layout of the file."""
    exp, ci = [], 0
    for o in cf.objs:
        if o[0] != "cicon":
            continue
        c = o[1]
        m = g.mono_len(c.w, c.h)
        ents = []
        for k, e in enumerate(c.entries[:c.count]):
            do = cf.entry_off[ci][k] + 22
            dl = e.planes * m
            mo = do + dl
            sel = None
            if e.has_sel:
                sdo = mo + m
                smo = sdo + e.planes * m
                if e.sel_mask is None:
                    smo = mo
                sel = (sdo, e.planes * m, smo, m)
            ents.append((e.planes_field, e.valid, do, dl, mo, m, sel))
        exp.append((c.w, c.h, len(ents), ents))
        ci += 1
    return exp


def fail_rc(rc):
    return rc is not None and 1 <= rc <= 127


# ---- cases: name -> fn(binary) -> None (pass) or a failure text ---------------------

CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


def add(name, fn):
    CASES.append((name, fn))


def c_valid(cf):
    def fn(b):
        rc, out, err = run(b, cf.blob)
        if san_bad(err, rc):
            return "rc=%s err=%s" % (rc, err.strip()[:100])
        if rc != 0 or err.strip() != "":
            return "rc=%s err=%r" % (rc, err.strip()[:100])
        if parse(out) != expect(cf):
            return "listing differs from the generator layout: %r" % out[-300:]
        return None
    return fn


def c_fail(blob, needles=("object 1",), exact=None, listing=None):
    """exit 1..127, message with all needles, no sanitizer; optional exact listing (cf)."""
    def fn(b):
        rc, out, err = run(b, blob.blob if hasattr(blob, "blob") else blob)
        if san_bad(err, rc):
            return "rc=%s err=%s" % (rc, err.strip()[:100])
        if not fail_rc(rc):
            return "rc=%s, expected 1..127 err=%r" % (rc, err.strip()[:100])
        for n in needles:
            if n not in err:
                return "message lacks %r: %r" % (n, err.strip()[:120])
        if exact is not None and parse(out) != expect(exact):
            return "listing differs from the generator layout: %r" % out[-300:]
        return None
    return fn


# valid files: planes 1..8 x selected image kinds
for n in range(1, 9):
    for sel in ("distinct", "samemask", None):
        add("valid-%dp-%s" % (n, sel), c_valid(g.single(n, sel)))


def pm(n, w, h):
    p = g.default_pix(n, w, h)
    return p, g.make_mask(p, n)


for w in (1, 8, 15, 16, 17, 31, 32, 33, 100):
    p, m = pm(2, w, 4)
    add("valid-w%d" % w, c_valid(g.build([("cicon", g.CIcon(w, 4, [g.Entry(2, p, m)]))])))

CF148 = g.chain_148()
add("chain-1-4-8", c_valid(CF148))


@case("chain-1-4-8-depths")
def _(b):
    rc, out, err = run(b, CF148.blob)
    o = parse(out)
    if san_bad(err, rc) or not o or [e[0] for e in o[0][3]] != [1, 4, 8] or o[0][2] != 3:
        return "rc=%s %r" % (rc, out[-200:])


CFMIX = g.build([("cicon", g.chain([(1, "distinct"), (2, None), (4, "samemask"), (8, "distinct")])),
                 ("icon",) + g.mono_icon(1)[1:], ("cicon", g.chain([(3, None), (5, "samemask")]))])
add("chain-mixed", c_valid(CFMIX))


@case("chain-mixed-sel-flags")
def _(b):
    rc, out, err = run(b, CFMIX.blob)
    o = parse(out)
    if san_bad(err, rc) or not o:
        return "rc=%s" % rc
    ents = o[0][3]
    if [e[6] is not None for e in ents] != [True, False, True, True]:
        return "selected flags %r" % [e[6] is not None for e in ents]
    if ents[2][6][2] != ents[2][4]:  # samemask: selected mask offset equals the normal mask offset
        return "samemask entry: sel mask %d != mask %d" % (ents[2][6][2], ents[2][4])


p, m = pm(1, 2048, 1)
add("size-2048x1", c_valid(g.build([("cicon", g.CIcon(2048, 1, [g.Entry(1, p, m)]))])))
p, m = pm(1, 16, 2048)
add("size-16x2048", c_valid(g.build([("cicon", g.CIcon(16, 2048, [g.Entry(1, p, m)]))])))

# planes field 0 and above 8: entry defect, message, exit 1, listing exact
for pl in (0, 9, 10, 11, 12, 13, 14, 15, 16, 24, 32):
    cf = g.build([("cicon", g.CIcon(16, 4, [g.Entry(pl, None, None)]))])
    add("defect-alone-%d" % pl, c_fail(cf, ("object 1", "entry 1"), exact=cf))

    def mk_chain(pl=pl):
        cf = g.build([("cicon", g.CIcon(16, 16, [g.entry_n(4, 16, "distinct", 16),
                                                 g.Entry(pl, None, None, sel_pix=True if pl else None),
                                                 g.entry_n(8, 16, None, 16)]))])

        def fn(b):
            rc, out, err = run(b, cf.blob)
            o = parse(out)
            if san_bad(err, rc) or not fail_rc(rc):
                return "rc=%s err=%s" % (rc, err.strip()[:100])
            if o != expect(cf) or len(o[0][3]) != 3:
                return "listing differs: %r" % out[-300:]
            if "entry 2" not in err or "object 1" not in err:
                return "message %r" % err.strip()[:100]
            if not (o[0][3][0][1] and o[0][3][2][1] and not o[0][3][1][1]):
                return "ok flags %r" % [e[1] for e in o[0][3]]
        return fn
    add("defect-chain-%d" % pl, mk_chain())

# entry size outside the file
for pl in (9, 16, 32):
    cf = g.build([("cicon", g.CIcon(16, 4, [g.Entry(pl, None, None, cut=5)])),
                  ("cicon", g.chain([(2, None)]))])
    add("cut-entry-%d" % pl, c_fail(cf))

_p, _m = pm(1, 16, 4)
_b = g.build([("cicon", g.CIcon(16, 4, [g.Entry(1, _p, _m)]))])
for pf in (65535, 40000, 32768):
    add("planes-field-%d-outside" % pf,
        c_fail(g.patch(_b.blob, _b.entry_off[0][0], ">H", pf), ("skipped",)))

# truncation at every position of a two-entry chain: never a crash; in the record never silent
_base = g.build([("cicon", g.chain([(1, "distinct"), (2, "samemask")]))])


@case("truncation-all-%d-positions-no-crash" % len(_base.blob))
def _(b):
    bad = []
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda c: (c, run(b, _base.blob[:c])), range(len(_base.blob))))
    for cut, (rc, out, err) in res:
        if san_bad(err, rc):
            bad.append((cut, rc, err[:80]))
    return str(bad[:3]) if bad else None


@case("truncation-in-record-nonzero-with-message")
def _(b):
    silent = []
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda c: (c, run(b, _base.blob[:c])), range(_base.rec_off[0], len(_base.blob))))
    for cut, (rc, out, err) in res:
        if rc == 0 or err.strip() == "":
            silent.append(cut)
    return "silent at cut %s" % silent[:5] if silent else None


_lastcut = g.single(2, "distinct")
add("last-entry-one-byte-short", c_fail(_lastcut.blob[:-1]))
add("last-entry-whole-file-valid", c_valid(_lastcut))

# entry count cap CICON_MAX_ENTRIES = 256 (SPEC.md section 5, P-0013)
for n in (255, 256, 257, 300):
    def mk_cap(n=n):
        p, m = pm(1, 16, 1)
        cf = g.build([("cicon", g.CIcon(16, 1, [g.Entry(1, p, m) for _ in range(n)]))])

        def fn(b):
            rc, out, err = run(b, cf.blob)
            o = parse(out)
            if san_bad(err, rc):
                return "rc=%s" % rc
            if n <= 256:
                return None if (rc == 0 and o == expect(cf)) else "rc=%s listing %r" % (rc, [x[2] for x in o])
            if not fail_rc(rc) or "object 1" not in err or "skipped" not in err or o:
                return "rc=%s err=%r listed=%r" % (rc, err.strip()[:100], [x[2] for x in o])
        return fn
    add("cap-%d" % n, mk_cap())


def tf(name, blob):
    add(name, c_fail(blob, ("object 1", "skipped")))


def mk(**kw):
    return g.build([("cicon", g.chain([(2, "distinct")])), ("cicon", g.chain([(3, None)]))], **kw)


for v in (0x7FFFFFFF, 0xFFFFFFF0, 0, 0xFFFFFFFF):
    tf("table-off-%x" % v, mk(ext_table_off=v))
_c = mk()
tf("table-off-past-end", mk(ext_table_off=len(_c.blob) + 100))
tf("table-off-eof", mk(ext_table_off=len(_c.blob)))
for v in (len(_c.blob) + 1000, 0, 0xFFFF):
    tf("rssize-%x" % v, mk(rssize=v))
tf("table-unterminated", mk(table_end=0))
tf("vrsn-no-ext", g.patch(_c.blob, 0, ">H", 0))
for sp in (1, 2, 5, 0x7FFFFFFF, 0xFFFFFFFF):
    tf("spec-%x" % sp, g.build([("cicon", g.CIcon(16, 4, [g.entry_n(1, 16, None, 4)], spec=sp))]))
_cfx = g.single(1)
for (w, h) in ((0, 4), (16, 0), (2049, 4), (16, 2049), (65535, 65535), (32768, 32768), (65535, 16), (0, 0)):
    blob = g.patch(_cfx.blob, _cfx.rec_off[0] + 22, ">H", w)
    blob = g.patch(blob, _cfx.rec_off[0] + 24, ">H", h)
    tf("size-%dx%d" % (w, h), blob)

# entry count faults of the record head: always a message and a non-zero exit
for cnt in (0xFFFFFFFF, 0x7FFFFFFF, 0x10000, 2, 1000):
    add("count-%x" % cnt, c_fail(g.patch(_cfx.blob, _cfx.rec_off[0] + 34, ">I", cnt)))


@case("count-0-safe")
def _(b):
    rc, out, err = run(b, g.patch(_cfx.blob, _cfx.rec_off[0] + 34, ">I", 0))
    o = parse(out)
    if san_bad(err, rc) or not o or o[0][2] != 0:
        return "rc=%s %r" % (rc, out[-100:])


# --- L2 regression (T-0010 security review): count 0xFFFFFFFF in a SHORT file ------------
def _short(cnt, keep):
    """Record with a huge count whose file ends keep bytes behind the CICONBLK head."""
    cf = g.single(1)
    blob = g.patch(cf.blob, cf.rec_off[0] + 34, ">I", cnt)
    return blob[:cf.rec_off[0] + 38 + keep]


for keep in (0, 24, 50, 70):
    add("L2-count-ffffffff-short-file-%d" % keep, c_fail(_short(0xFFFFFFFF, keep), ()))
# an entry count larger than the data present (consistent file, too few entries)
add("count-larger-than-data-3-of-1", c_fail(g.patch(_cfx.blob, _cfx.rec_off[0] + 34, ">I", 3),
                                            ("object 1", "skipped")))
# a count above CICON_MAX_ENTRIES = 256 with the data present: object skipped with a message
_pp, _mm = pm(1, 16, 1)
_over = g.build([("cicon", g.CIcon(16, 1, [g.Entry(1, _pp, _mm) for _ in range(257)])),
                 ("cicon", g.chain([(2, None)]))])
add("count-above-256-skipped-with-message", c_fail(_over, ("object 1", "too large", "skipped")))


def _cyc(cnt, mode):
    p, m = pm(1, 16, 4)
    p2, m2 = pm(2, 16, 4)
    e1, e2 = g.Entry(1, p, m), g.Entry(2, p2, m2)
    if mode == "self":
        e1.next_res = lambda offs, i: offs[0]
        es = [e1]
    else:
        e1.next_res = lambda offs, i: offs[1]
        e2.next_res = lambda offs, i: offs[0]
        es = [e1, e2]
    return g.build([("cicon", g.CIcon(16, 4, es, count=cnt))])


# cyclic next_res: with a consistent count only asserted SAFE (no signal, no hang, entries correct)
for mode, good_cnt, bad_cnt in (("self", 1, 2), ("two", 2, 3)):
    def mk_cyc(mode=mode, good_cnt=good_cnt):
        cf = _cyc(good_cnt, mode)

        def fn(b):
            rc, out, err = run(b, cf.blob)
            if san_bad(err, rc):
                return "rc=%s %s" % (rc, err.strip()[:80])
            if parse(out) != expect(cf):
                return "entries differ: %r" % out[-200:]
        return fn
    add("cycle-%s-consistent" % mode, mk_cyc())
    for cnt in (bad_cnt, 0x10000, 0xFFFFFFFF):
        add("cycle-%s-count-%x" % (mode, cnt), c_fail(_cyc(cnt, mode).blob))


# ---- driver --------------------------------------------------------------------------

def suite(binary, workers=8, quiet=False):
    """Returns (n, [(name, text)]) for one binary."""
    def one(c):
        name, fn = c
        try:
            return name, fn(binary)
        except Exception as e:  # noqa: BLE001 - a crash of a check is a failure
            return name, "check raised %r" % e
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, CASES))
    fails = [(n, t) for n, t in res if t]
    if not quiet:
        for n, t in fails:
            print("FAIL %s: %s" % (n, t))
    return len(res), fails


# ---- selftest: mutants of a scratch copy of src/cicon.c, stub binaries ------------------

MUTANTS = [
    # name, old text, new text (exactly one occurrence in src/cicon.c)
    ("extent-off-by-one", "e->data_off = off + CI_HEAD;", "e->data_off = off + CI_HEAD + 1;"),
    ("mask-extent-off-by-one", "e->mask_off = e->data_off + pb;", "e->mask_off = e->data_off + pb + 1;"),
    ("bounds-check-removed", " ||\n        !rsc_range_ok(r->size, off, 1, sz))\n        return \"entry size lies outside",
     ")\n        return \"entry size lies outside"),
    ("bounds-check-weakened", "!rsc_range_ok(r->size, off, 1, sz))", "!rsc_range_ok(r->size, off, 1, sz > 8 ? sz - 8 : sz) && 0)"),
    ("record-end-no-progress", "        pos += size;\n    }\n    *end = pos;", "        pos += 0 * size;\n    }\n    *end = pos;"),
    ("record-end-no-count-bound", "for (k = 0; k < h.count; k++) { /* each step", "for (k = 0; k < 0xFFFFFFFFul; k++) { /* each step"),
    ("planes-above-8-valid", "e->valid = e->planes >= 1 && e->planes <= CICON_MAX_PLANES;", "e->valid = e->planes >= 1;"),
    ("entry-cap-removed", "if (h->count > CICON_MAX_ENTRIES)", "if (h->count > 0x7FFFFFFFul)"),
    ("sel-mask-fallback-removed", "e->sel_mask_off = e->mask_off;", ";"),
]


def build_variant(d, name, old, new):
    sd = os.path.join(d, name)
    shutil.copytree(os.path.join(ROOT, "src"), sd)
    path = os.path.join(sd, "cicon.c")
    with open(path) as f:
        s = f.read()
    if s.count(old) != 1:
        return None, "mutation text of %s found %d times" % (name, s.count(old))
    with open(path, "w") as f:
        f.write(s.replace(old, new))
    exe = os.path.join(d, "bin-" + name)
    pc = subprocess.run(["pkg-config", "--cflags", "--libs", "libpng"], capture_output=True, text=True)
    cmd = ["gcc", "-std=c99", "-O0", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
           "-w"] + [os.path.join(sd, f) for f in sorted(os.listdir(sd)) if f.endswith(".c")] + \
          ["-o", exe] + pc.stdout.split()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return None, "compile of %s failed: %s" % (name, r.stderr[-300:])
    return exe, None


def selftest():
    bad = 0

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + str(detail)))
        bad += 0 if ok else 1
    names = [n for n, _ in CASES]
    check("case names unique (%d cases)" % len(names), len(set(names)) == len(names))
    d = tempfile.mkdtemp(prefix="cparse-self-")
    try:
        # stubs
        for sname, body, tmo in (("exit0-no-output", "exit 0", None), ("sigsegv", "kill -SEGV $$", None),
                                 ("sanitizer-text", "echo '==1==ERROR: AddressSanitizer: x' >&2; exit 1", None),
                                 ("hang", "sleep 5", 1)):
            p = os.path.join(d, "stub-" + sname)
            with open(p, "w") as f:
                f.write("#!/bin/sh\n" + body + "\n")
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
            global TIMEOUT
            old = TIMEOUT
            if tmo:
                TIMEOUT = tmo
            try:
                n, fl = suite(p, quiet=True)
            finally:
                TIMEOUT = old
            # a stub passes nothing a real parser must pass: every valid-* case fails
            vfail = [x for x, _ in fl if x.startswith("valid-")]
            check("stub %s fails (%d of %d cases)" % (sname, len(fl), n),
                  len(fl) >= 100 and len(vfail) == 24 + 9, "only %d fail" % len(fl))
        # product binary must pass the unmutated variant
        ok_exe, err = build_variant(d, "none", "e->data_off = off + CI_HEAD;", "e->data_off = off + CI_HEAD;")
        check("unmutated scratch build passes", ok_exe is not None and not suite(ok_exe, quiet=True)[1], err)
        # mutants (one worker thread per build)
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            built = list(ex.map(lambda m: (m[0],) + build_variant(d, *m), MUTANTS))
        for name, exe, err in built:
            if exe is None:
                check("mutant %s" % name, False, err)
                continue
            n, fl = suite(exe, quiet=True)
            check("mutant %s is caught (%d of %d cases fail, first: %s)" % (name, len(fl), n, fl[0][0] if fl else "-"),
                  bool(fl))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("%d selftest failure(s)" % bad if bad else "selftest passed")
    return 1 if bad else 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    bins, san, i = [], False, 0
    while i < len(argv):
        if argv[i] == "--binary" and i + 1 < len(argv):
            bins.append(argv[i + 1])
            i += 1
        elif argv[i] == "--san":
            san = True
        elif argv[i] == "--list":
            for n, _ in CASES:
                print(n)
            return 0
        else:
            print("usage: test_cparse.py [--binary PATH]... [--san] [--list] | --selftest")
            return 2
        i += 1
    if not bins:
        bins = [os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")]
    nfail = 0
    for b in bins:
        if not os.path.exists(b):
            print("binary missing: %s" % b)
            return 77
        n, fl = suite(b)
        print("%s: %d cases, %d failed" % (b, n, len(fl)))
        nfail += len(fl)
    print("%d failed" % nfail if nfail else "all passed")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
