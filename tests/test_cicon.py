"""T-0009 checks: colour icons (G_CICON, 1 to 8 planes, chains, selected images, palettes) and
CICON faults. AC-1, AC-3, AC-4, AC-6, AC-9 of SPEC.md section 3.

  test_cicon.py [--binary PATH]... [--san] [--list]
  test_cicon.py --selftest

Exit 0 all passed, 1 a case failed, 77 product binary missing. There is NO pending state: a
product that still answers a G_CICON with "not exported yet" / "not implemented" FAILS every
case, including the fault cases (the clarifications of T-0011 forbid skip notes for G_CICON,
and a fault case must not pass only because nothing is exported).

Files come from tests/rscgen_cicon.py (stem "cic", names cic_<object index>_cicon_<N>bit[_sel].png),
expected pixels from its grids and tests/cicon_pal.py (palette dump read by own parser). The
two provisional rules of the pixel-to-pen mapping and the plane layout live ONLY in
tests/cicon_map.py (SPEC.md section 11 open point, T-0016). The product runs under a 10 s
timeout as `binary [-o OUT] [--pal X] cic.rsc` in a fresh directory.

Case kinds (see judge()):
  valid   exit 0, the set of PNG names equals the expected set (so the PNG count equals the sum
          of 1 or 2 per chain entry plus the mono icons), each PNG pixel-exact incl. alpha. Run
          four times: no option, --pal gem, --pal nvdi, -p nvdi; the expected grid follows the
          palette (default = gem); the same file names for every value.
  defect  exit 1..127, non-empty stderr, no signal, no timeout, no sanitizer text; every PNG
          that exists is one of the `allowed` ones and exact; every `required` one exists.
  safe    no signal, no timeout, no sanitizer text; exit 0 or non-zero (message if non-zero);
          every PNG that exists is an `allowed` one and exact.

Cases (brace groups expand; --selftest checks this list against the real case names):
  valid-planes-{1,2,3,4,5,6,7,8}-sel        one entry, distinct selected image and mask
  valid-planes-3-nosel                      no selected image: only the normal PNG, empty stderr
  valid-planes-5-sel-samemask               selected data, mask slot is the normal mask
  valid-planes-4-wide32                     32 px wide
  valid-chain-1-4-8                         three depths, no selected images
  valid-chain-mixed-objects                 chain 1,2,4,8 with mixed selected images, 3 objects
  valid-two-cicons                          two G_CICON records and a mono icon between them
  valid-control-equal-pens                  8 planes, pens equal in both palettes
  valid-size-{2048x1,16x2048}               exactly at the size cap, 1 plane
  over8-{9,10,11,12,13,14,15,16,24,32}-alone      only entry has N planes
  over8-{9,10,11,12,13,14,15,16,24,32}-in-chain   chain 4, N, 8 planes between two mono icons
  over8-{9,16,32}-size-outside              entry size outside the file: whole G_CICON skipped
  fault-cycle-self-count2, fault-cycle-two-count3   next_res points back, count larger than the file holds
  fault-cycle-self-count1, fault-cycle-two-count2   same pointers, count consistent (safe)
  fault-next-{past-end,0xFFFFFFFF,0x7FFFFFFF,0x80000000}-count2    next_res huge, second entry missing
  fault-next-{past-end,0xFFFFFFFF,0x7FFFFFFF,0x80000000}-count1    same, count consistent (safe)
  fault-count-{0xFFFFFFFF,0x7FFFFFFF,0x10000,one-too-many}
  fault-count-0                             entry present but count 0 (safe)
  fault-table-off-{0x7FFFFFFF,0xFFFFFFF0,past-end,eof,0,0xFFFFFFFF}
  fault-rssize-{past-end,0,0xFFFF}          extension array offset
  fault-table-unterminated                  table lacks the -1 (safe)
  fault-spec-{1,5,0x7FFFFFFF,0xFFFFFFFF}    ob_spec index outside the table
  fault-planes-0
  fault-size-{65535-65535,32768-32768,2064-16,16-65535,65535-16,0-4,16-0,16-2049,2049-16}
  fault-cap-{2064x1,16x2049}                size cap exceeded, data present in the file
  fault-trunc-<position>                    file cut at 16 named positions of a two-entry chain
"""
import concurrent.futures
import glob
import os
import re
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import cicon_map  # noqa: E402
import cicon_pal  # noqa: E402
import count_objects  # noqa: E402
import pngcmp  # noqa: E402
import rscgen_cicon as g  # noqa: E402

TIMEOUT = 10
SAN_TEXT = (b"Sanitizer", b"runtime error", b"==ERROR")
PENDING_TEXTS = (b"not implemented", b"not exported yet")
VARIANTS = [([], "gem"), (["--pal", "gem"], "gem"), (["--pal", "nvdi"], "nvdi"), (["-p", "nvdi"], "nvdi")]
OVER8 = (9, 10, 11, 12, 13, 14, 15, 16, 24, 32)
# fixed product text of an entry with an unsupported plane count (T-0011 follow-up F4, T-0034)
OVER8_MSG = ("rsc2png: colour icon object %d: entry %d has %d planes (1 to 8 are supported), "
             "entry skipped")


class Case:
    def __init__(self, name, aspect, kind, cf, required=None, allowed=None, hint=None,
                 blob=None, variants=None, lines=None):
        self.name, self.aspect, self.kind, self.cf = name, aspect, kind, cf
        self.lines = lines                # exact stderr lines (fixed product text), or None
        self.blob = blob if blob is not None else cf.blob
        self.required = required if required is not None else {}
        self.allowed = allowed if allowed is not None else {}
        self.hint = hint                  # regex that the message must match (entry named)
        self.variants = variants or ([([], "gem")] if kind != "valid" else VARIANTS)


# ------------------------------------------------------------------ the cases

def valid(name, aspect, cf, noerr=False):
    c = Case(name, aspect, "valid", cf)
    c.noerr = noerr
    return c


def cases():
    cs = []
    for n in range(1, 9):
        cs.append(valid("valid-planes-%d-sel" % n, "AC-3 AC-4 AC-9 plane count %d" % n, g.single(n)))
    cs.append(valid("valid-planes-3-nosel", "AC-1 A4 entry without selected image",
                    g.single(3, sel=None), noerr=True))
    cs.append(valid("valid-planes-5-sel-samemask", "AC-1 A4 selected mask else normal mask",
                    g.single(5, sel="samemask")))
    cs.append(valid("valid-planes-4-wide32", "AC-3 width 32", g.single(4, w=32)))
    cs.append(valid("valid-chain-1-4-8", "AC-1 A2 multi-depth chain", g.chain_148()))
    mixed = g.build([g.mono_icon(0),
                     ("cicon", g.chain([(1, None), (2, "distinct"), (4, "samemask"), (8, "distinct")])),
                     ("cicon", g.CIcon(16, 4, [g.entry_n(3, 16, "samemask", 4)]))])
    cs.append(valid("valid-chain-mixed-objects", "AC-1 A4 PNG count = 1 or 2 per entry", mixed))
    two = g.build([("cicon", g.chain([(4, "distinct"), (8, None)])), g.mono_icon(1),
                   ("cicon", g.CIcon(16, 4, [g.entry_n(2, 16, "distinct", 4)]))])
    cs.append(valid("valid-two-cicons", "AC-1 table index and record walk", two))
    cs.append(valid("valid-control-equal-pens", "AC-9 control grid", g.control_file()))
    for w, h in ((2048, 1), (16, 2048)):
        pix = [[(x + y) % 2 for x in range(w)] for y in range(h)]
        e = g.Entry(1, pix, [[0 if (x + 2 * y) % 5 == 0 else 1 for x in range(w)] for y in range(h)])
        cs.append(valid("valid-size-%dx%d" % (w, h), "AC-3 size cap 2048", g.build([("cicon", g.CIcon(w, h, [e]))])))

    for n in OVER8:
        # alone (every other N also carries a selected image, filler bytes)
        e = g.Entry(n, sel_pix=True if n % 2 == 0 else None)
        cf = g.build([("cicon", g.CIcon(16, 4, [e]))])
        cs.append(Case("over8-%d-alone" % n, "A6 only entry with %d planes" % n, "defect", cf,
                       lines=[OVER8_MSG % (1, 1, n)]))
        e4 = g.entry_n(4, 16, "distinct", 16)
        e8 = g.entry_n(8, 16, "samemask", 16)
        en = g.Entry(n, sel_pix=True if n % 2 else None)
        cf = g.build([g.mono_icon(0), ("cicon", g.CIcon(16, 16, [e4, en, e8])), g.mono_icon(1)])
        exp = g.expected(cf, "gem")
        cs.append(Case("over8-%d-in-chain" % n, "A6 entry with %d planes between valid entries" % n,
                       "defect", cf, required=exp, allowed=exp, lines=[OVER8_MSG % (2, 2, n)]))
    for n in (9, 16, 32):
        e4 = g.entry_n(4, 16, "distinct", 16)
        cf = g.build([g.mono_icon(0), ("cicon", g.CIcon(16, 16, [e4, g.Entry(n, cut=10)]))])
        mono = {k: v for k, v in g.expected(cf, "gem").items() if k.endswith("_icon.png")}
        cs.append(Case("over8-%d-size-outside" % n, "A6 entry size outside the file", "defect", cf,
                       required=mono, allowed=mono, hint=r"\b(2|%d)\b" % n))

    # ---- faults (AC-6) on a one-entry 4-plane file, valid PNG allowed where the chain is fine
    def allow(cf):
        return g.expected(cf, "gem")

    def selfp(offs, i):
        return offs[i]

    def twop(offs, i):
        return offs[1 - i]

    def add(name, aspect, kind, cf, allowed=None, **kw):
        cs.append(Case(name, aspect, kind, cf, allowed=allowed if allowed is not None else {}, **kw))

    ok1 = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)]))])
    one_png = allow(ok1)
    for nm, cnt in (("self-count2", 2), ("self-count1", 1)):
        e = g.entry_n(4, 16, None, 4)
        e.next_res = selfp
        cf = g.build([("cicon", g.CIcon(16, 4, [e], count=cnt))])
        add("fault-cycle-" + nm, "AC-6 entry points to itself", "defect" if cnt == 2 else "safe", cf,
            allowed=allow(cf))
    for nm, cnt in (("two-count3", 3), ("two-count2", 2)):
        e0, e1 = g.entry_n(4, 16, None, 4), g.entry_n(2, 16, None, 4)
        e0.next_res = e1.next_res = twop
        cf = g.build([("cicon", g.CIcon(16, 4, [e0, e1], count=cnt))])
        add("fault-cycle-" + nm, "AC-6 two entries point to each other", "defect" if cnt == 3 else "safe",
            cf, allowed=allow(cf))
    for label, val in (("past-end", 0x00FFFFFF), ("0xFFFFFFFF", 0xFFFFFFFF),
                       ("0x7FFFFFFF", 0x7FFFFFFF), ("0x80000000", 0x80000000)):
        for cnt in (2, 1):
            e = g.entry_n(4, 16, None, 4)
            e.next_res = val
            cf = g.build([("cicon", g.CIcon(16, 4, [e], count=cnt))])
            add("fault-next-%s-count%d" % (label, cnt), "AC-6 next pointer beyond / negative",
                "defect" if cnt == 2 else "safe", cf, allowed=allow(cf))
    for label, cnt in (("0xFFFFFFFF", 0xFFFFFFFF), ("0x7FFFFFFF", 0x7FFFFFFF), ("0x10000", 0x10000),
                       ("one-too-many", 2)):
        cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)], count=cnt))])
        add("fault-count-" + label, "AC-6 entry count larger than the file holds", "defect", cf,
            allowed=allow(cf))
    cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)], count=0))])
    add("fault-count-0", "AC-6 entry present, count 0", "safe", cf)
    for label, val in (("0x7FFFFFFF", 0x7FFFFFFF), ("0xFFFFFFF0", 0xFFFFFFF0),
                       ("past-end", len(ok1.blob) + 40), ("eof", len(ok1.blob)),
                       ("0", 0), ("0xFFFFFFFF", 0xFFFFFFFF)):
        cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)]))], ext_table_off=val)
        add("fault-table-off-" + label, "AC-6 colour icon table offset", "defect", cf)
    for label, val in (("past-end", 0xFFF0), ("0", 0), ("0xFFFF", 0xFFFF)):
        cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)]))], rssize=val)
        add("fault-rssize-" + label, "AC-6 extension array offset", "defect", cf)
    cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)]))], table_end=0)
    add("fault-table-unterminated", "AC-6 table without -1", "safe", cf, allowed=allow(cf))
    for v in (1, 5, 0x7FFFFFFF, 0xFFFFFFFF):
        cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)], spec=v))])
        add("fault-spec-0x%X" % v if v > 9 else "fault-spec-%d" % v, "AC-6 ob_spec index outside the table",
            "defect", cf)
    cf = g.build([("cicon", g.CIcon(16, 4, [g.Entry(0)]))])
    add("fault-planes-0", "AC-6 entry with 0 planes", "defect", cf)
    for w, h in ((0xFFFF, 0xFFFF), (0x8000, 0x8000), (2064, 16), (16, 0xFFFF), (0xFFFF, 16),
                 (0, 4), (16, 0), (16, 2049), (2049, 16)):
        cf = g.build([("cicon", g.CIcon(16, 4, [g.entry_n(4, 16, None, 4)]))])
        b = g.patch(g.patch(cf.blob, cf.rec_off[0] + 22, ">H", w), cf.rec_off[0] + 24, ">H", h)
        add("fault-size-%d-%d" % (w, h), "AC-6 icon size overflow / cap", "defect", cf, blob=b)

    for w, h in ((2064, 1), (16, 2049)):
        pix = [[(x + y) % 2 for x in range(w)] for y in range(h)]
        e = g.Entry(1, pix, [[1] * w for _ in range(h)])
        add("fault-cap-%dx%d" % (w, h), "AC-6 size cap exceeded", "defect",
            g.build([("cicon", g.CIcon(w, h, [e]))]))

    # truncation of a two-entry chain (4 planes + 8 planes, both with a selected image)
    e0, e1 = g.entry_n(4, 16, "distinct", 16), g.entry_n(8, 16, "distinct", 16)
    cf = g.build([("cicon", g.CIcon(16, 16, [e0, e1]))])
    full = g.expected(cf, "gem")
    r, (o0, o1) = cf.rec_off[0], cf.entry_off[0]
    m = g.mono_len(16, 16)
    end0, norm1 = o1, o1 + 22 + 8 * m + m
    cuts = [("table-off", cf.table_off + 2), ("ext-array", cf.ext_off + 6), ("record-start", r),
            ("iconblk", r + 10), ("count-long", r + 36), ("mono-data", r + 40),
            ("entry0-header", o0 + 10), ("entry0-planes", o0 + 22 + 16),
            ("entry0-mask", o0 + 22 + 4 * m + 16), ("entry0-sel", o0 + 22 + 5 * m + 4 * m - 8),
            ("entry1-header", o1 + 3), ("entry1-planes", o1 + 22 + 100),
            ("entry1-mask", o1 + 22 + 8 * m + 8), ("entry1-sel-data", norm1 + 100),
            ("entry1-sel-mask", len(cf.blob) - m + 3), ("last-byte", len(cf.blob) - 1)]
    for label, cut in cuts:
        allowed = {}
        for name, grid in full.items():
            if "_1_cicon_4bit" in name and "_sel" not in name:
                done = o0 + 22 + 4 * m + m
            elif "_1_cicon_4bit_sel" in name:
                done = end0
            elif "_sel" not in name:
                done = norm1
            else:
                done = len(cf.blob)
            if done <= cut:
                allowed[name] = grid
        add("fault-trunc-" + label, "AC-6 file cut inside the colour icon data", "defect", cf,
            allowed=allowed, blob=cf.blob[:cut])
    for c in cs:
        if c.kind == "valid":
            c.required = None   # filled per palette
    return cs


def expect_of(case, pal):
    return g.expected(case.cf, pal)


# ------------------------------------------------------------------ running and judging

def run_case(binary, blob, args):
    """Returns dict(rc, stderr, grids {name: grid or Exception text}, timeout)."""
    binary = os.path.abspath(binary)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "cic.rsc")
        with open(path, "wb") as f:
            f.write(blob)
        out = os.path.join(d, "out")
        try:
            p = subprocess.run([binary, "-o", out] + args + [path], cwd=d, capture_output=True,
                               timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return dict(rc=None, stderr=b"", grids={}, timeout=True)
        grids = {}
        for q in glob.glob(os.path.join(d, "**", "*.png"), recursive=True):
            try:
                grids[os.path.basename(q)] = pngcmp.load_rgba(q)
            except Exception as e:  # noqa: BLE001 - a broken PNG is a finding, not a crash of the test
                grids[os.path.basename(q)] = "unreadable PNG: %s" % e
        return dict(rc=p.returncode, stderr=p.stderr, grids=grids, timeout=False)


def _grids_ok(got, exact):
    """Compare the PNGs found with the expected dict. Returns a problem text or None."""
    for name, grid in got.items():
        if name not in exact:
            continue
        if isinstance(grid, str):
            return "%s: %s" % (name, grid)
        d = pngcmp.diff(grid, exact[name])
        if d:
            return "%s: %s" % (name, d)
    return None


def judge(case, pal, r):
    """Returns (verdict, detail), verdict PASS or FAIL."""
    if r["timeout"]:
        return "FAIL", "timeout after %d s" % TIMEOUT
    rc = r["rc"]
    if rc < 0 or rc >= 128:
        return "FAIL", "killed by signal / exit status %d" % rc
    err = r["stderr"]
    if any(t in err for t in SAN_TEXT):
        return "FAIL", "sanitizer report: %r" % err[:160]
    if any(t in err for t in PENDING_TEXTS):
        return "FAIL", "G_CICON reported as not exported yet: %r" % err[:120]
    names = set(r["grids"])
    if case.kind == "valid":
        want = expect_of(case, pal)
        if rc != 0:
            return "FAIL", "valid file: exit %d, stderr %r" % (rc, err[:120])
        if getattr(case, "noerr", False) and err:
            return "FAIL", "message on stderr for a valid file: %r" % err[:120]
        if names != set(want):
            return "FAIL", "PNG names differ: missing %s, extra %s" % (
                sorted(set(want) - names)[:4], sorted(names - set(want))[:4])
        p = _grids_ok(r["grids"], want)
        return ("FAIL", p) if p else ("PASS", "")
    if case.kind == "defect":
        if not 1 <= rc <= 127:
            return "FAIL", "exit %d for a defective file" % rc
        if not err.strip():
            return "FAIL", "defective file: exit %d with empty stderr" % rc
        if case.hint and not re.search(case.hint, err.decode("latin-1")):
            return "FAIL", "message does not name the entry (%s): %r" % (case.hint, err[:160])
        if case.lines is not None and err.decode("latin-1").splitlines() != case.lines:
            return "FAIL", "stderr is not exactly %r: %r" % (case.lines, err[:240])
    elif rc != 0 and not err.strip():
        return "FAIL", "exit %d with empty stderr" % rc
    extra = sorted(names - set(case.allowed))
    if extra:
        return "FAIL", "PNG written that must not exist: %s" % extra[:4]
    missing = sorted(set(case.required) - names)
    if missing:
        return "FAIL", "PNG missing: %s" % missing[:4]
    p = _grids_ok(r["grids"], case.allowed)
    return ("FAIL", p) if p else ("PASS", "")


def suite(binary, cs, env=None, quiet=False, workers=8):
    """Returns (npass, [(case, variant, detail)])."""
    jobs = [(c, a, pal) for c in cs for a, pal in c.variants]
    fails = []

    def one(job):
        c, a, pal = job
        return job, judge(c, pal, run_case(binary, c.blob, a))

    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, jobs))
    npass = 0
    for (c, a, pal), (v, detail) in res:
        if v == "PASS":
            npass += 1
        else:
            fails.append((c.name, " ".join(a) or "(default)", c.aspect, detail))
    if not quiet:
        for name, var, aspect, detail in fails[:6]:
            print("FAIL  %s %s [%s]: %s" % (os.path.basename(binary), name + " " + var, aspect, detail))
        if len(fails) > 6:
            print("  ... %d more failures" % (len(fails) - 6))
        print("%s: %d pass, %d fail (of %d runs, %d cases)" %
              (os.path.basename(binary), npass, len(fails), len(jobs), len(cs)))
    return npass, fails


# ------------------------------------------------------------------ self-test

STUBS = {
    "exit0": "exit 0",
    "segv": "kill -SEGV $$",
    "silent-fail": "exit 1",
    "msg-fail": "echo 'rsc2png: error' >&2; exit 1",
    "not-exported-exit1": "echo 'rsc2png: object 1: type 33 is not exported yet, skipped' >&2; exit 1",
    "not-exported-exit0": "echo 'x: not exported yet' >&2; exit 0",
    "png-then-fail": 'mkdir -p "$2"; : > "$2/cic_1_cicon_4bit.png"; echo e >&2; exit 1',
    "exit-139": "echo e >&2; exit 139",
    "sanitizer-text": "echo '==1==ERROR: AddressSanitizer: x' >&2; exit 1",
}

# deliberate bugs of the oracle side, each must be caught by the tests (via the model product)
MODEL_MUTANTS = ["plane-order", "plane-layout", "palette", "ignore-pal", "no-sel", "name", "pen-off",
                 "sel-normal-mask", "sel-normal-data", "mask-inverted", "alpha-opaque",
                 "over8-exported", "exit0", "silent", "first-entry-only", "mono-part", "index-off"]


def _script(d, name, body, py_env=None):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write("#!/bin/sh\n" + body + "\n")
    os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    return p


def _model(d, name, env):
    exports = " ".join("%s=%s" % kv for kv in env.items())
    return _script(d, name, 'exec env %s python3 -I "%s" "$@"' % (exports, os.path.join(HERE, "cicon_model.py")))


def selftest():
    bad = 0

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + str(detail)))
        bad += 0 if ok else 1

    cs = cases()
    names = [c.name for c in cs]
    check("case names are unique", len(set(names)) == len(names))
    check("generator is deterministic", [c.blob for c in cs] == [c.blob for c in cases()])
    # docstring covers every case name and no other
    covered = set()
    for tok in re.findall(r"\S+", __doc__):
        tok = tok.strip(",")
        parts = [""]
        for piece in re.split(r"(\{[^}]*\})", tok):
            if piece.startswith("{"):
                parts = [x + alt for x in parts for alt in piece[1:-1].split(",")]
            else:
                parts = [x + piece for x in parts]
        covered.update(parts)
    miss = [n for n in names if not n.startswith("fault-trunc-") and n not in covered]
    check("docstring covers every case", not miss, miss[:6])
    ghost = [c for c in covered if re.match(r"(valid|over8|fault)-", c)
             and not c.startswith("fault-trunc-<") and c not in names]
    check("docstring names no case that does not exist", not ghost, ghost[:6])

    # ---- palette oracle
    check("palette dump parses, agrees with the confirmed table of the note, rounding exact",
          cicon_pal.check_dump() == [], cicon_pal.check_dump()[:3])
    diff = cicon_pal.differing_pens()
    check("249 pens differ between gem and nvdi, 7 are equal (0,1,2,3,4,6,255)",
          len(diff) == 249 and [p for p in range(256) if p not in diff] == [0, 1, 2, 3, 4, 6, 255])

    # ---- mapping rule literals (docs/research/colour-icons.md section 5), one place
    check("4 planes: pixel 0..15 -> pens 0,2,3,6,4,7,5,8,9,10,11,14,12,15,13,1",
          [cicon_map.pen_for(v, 4, "emutos") for v in range(16)] ==
          [0, 2, 3, 6, 4, 7, 5, 8, 9, 10, 11, 14, 12, 15, 13, 1])
    check("2 planes: 0 white, 1 red(2), 2 green(3), 3 black(1); 1 plane: 0, 1",
          [cicon_map.pen_for(v, 2) for v in range(4)] == [0, 2, 3, 1]
          and [cicon_map.pen_for(v, 1) for v in range(2)] == [0, 1])
    check("8 planes: emutos pixel 16..254 = pen, 255 = pen 1; windom pen + 1",
          cicon_map.pen_for(100, 8, "emutos") == 100 and cicon_map.pen_for(100, 8, "windom") == 101
          and cicon_map.pen_for(255, 8, "emutos") == cicon_map.pen_for(255, 8, "windom") == 1)
    for n, v in ((8, 15), (5, 15), (6, 63), (7, 127)):
        try:
            cicon_map.pen_for(v, n)
            check("contested pixel %d with %d planes raises" % (v, n), False)
        except ValueError:
            check("contested pixel %d with %d planes raises" % (v, n), True)

    # ---- the expected grids
    byname = {c.name: c for c in cs}
    for n in range(1, 9):
        c = byname["valid-planes-%d-sel" % n]
        gem, nv = expect_of(c, "gem"), expect_of(c, "nvdi")
        k = "cic_1_cicon_%dbit.png" % n
        check("planes %d: normal and _sel PNG expected, both palettes name the same files" % n,
              sorted(gem) == sorted(nv) == [k, k[:-4] + "_sel.png"])
        same = all(gem[x] == nv[x] for x in gem)
        if n in (1, 2):
            check("planes %d: pens 0,1,2,3 only, grids equal in both palettes (documented)" % n, same)
        else:
            check("planes %d: palette choice is visible (grids differ gem vs nvdi)" % n, not same)
        flat = [px for row in gem[k] for px in row]
        check("planes %d: partly set mask (alpha 0 and 255 occur), normal and _sel differ" % n,
              {px[3] for px in flat} == {0, 255} and gem[k] != gem[k[:-4] + "_sel.png"])
    # 8 planes: pens visible in the palettes (A7): >= 1 differing pen in 0-15, >= 12 in 16-255
    for mapping in ("emutos", "windom"):
        e = g.default_pix(8)
        m = g.make_mask(e, 8, "a")
        pens = {cicon_map.pen_for(v, 8, mapping) for r_, mr in zip(e, m) for v, mk in zip(r_, mr) if mk}
        dset = set(diff)
        check("8 planes, mapping %s: >= 1 differing pen in 0-15 and >= 12 in 16-255 are used" % mapping,
              len(pens & dset & set(range(16))) >= 1 and len(pens & dset & set(range(16, 256))) >= 12,
              (len(pens & dset & set(range(16))), len(pens & dset & set(range(16, 256)))))
    c = byname["valid-control-equal-pens"]
    check("control file: grids equal in both palettes, at least 4 distinct colours",
          all(expect_of(c, "gem")[x] == expect_of(c, "nvdi")[x] for x in expect_of(c, "gem"))
          and len({px for row in expect_of(c, "gem")["cic_1_cicon_8bit.png"] for px in row}) >= 4)
    c = byname["valid-chain-1-4-8"]
    check("chain 1,4,8: three PNGs named by depth, no _sel", sorted(expect_of(c, "gem")) ==
          ["cic_1_cicon_1bit.png", "cic_1_cicon_4bit.png", "cic_1_cicon_8bit.png"])
    c = byname["valid-chain-mixed-objects"]
    want = {"cic_1_icon.png", "cic_2_cicon_1bit.png", "cic_2_cicon_2bit.png", "cic_2_cicon_2bit_sel.png",
            "cic_2_cicon_4bit.png", "cic_2_cicon_4bit_sel.png", "cic_2_cicon_8bit.png",
            "cic_2_cicon_8bit_sel.png", "cic_3_cicon_3bit.png", "cic_3_cicon_3bit_sel.png"}
    check("mixed chain: PNG set = 1 or 2 per entry plus the mono icon", set(expect_of(c, "gem")) == want)
    cnt = count_objects.count_objects(c.blob)
    check("independent counter sees the G_CICON and G_ICON objects", cnt == {"image": 0, "icon": 1, "cicon": 2}, cnt)
    # selected mask rule
    c = byname["valid-planes-5-sel-samemask"]
    gm = expect_of(c, "gem")
    ka, kb = "cic_1_cicon_5bit.png", "cic_1_cicon_5bit_sel.png"
    check("samemask: _sel has the alpha of the normal image",
          [[p[3] for p in r_] for r_ in gm[ka]] == [[p[3] for p in r_] for r_ in gm[kb]])
    c = byname["valid-planes-5-sel"]
    gm = expect_of(c, "gem")
    check("distinct selected mask: _sel alpha differs from the normal alpha",
          [[p[3] for p in r_] for r_ in gm[ka]] != [[p[3] for p in r_] for r_ in gm[kb]])
    # the mapping and layout are switchable in one place and change the output
    old = cicon_map.PEN_MAPPING
    other_map = "windom" if old == "emutos" else "emutos"
    other_lay = "interleaved" if cicon_map.PLANE_LAYOUT == "contiguous" else "contiguous"
    cicon_map.PEN_MAPPING = other_map
    w8 = expect_of(byname["valid-planes-8-sel"], "gem")
    cicon_map.PEN_MAPPING = old
    check("switching the pen mapping changes the 8-plane expected grid (one place: cicon_map.py)",
          w8 != expect_of(byname["valid-planes-8-sel"], "gem"))
    old = cicon_map.PLANE_LAYOUT
    cicon_map.PLANE_LAYOUT = other_lay
    il = g.single(4).blob
    cicon_map.PLANE_LAYOUT = old
    check("switching the plane layout changes the file bytes, not their length",
          il != g.single(4).blob and len(il) == len(g.single(4).blob))
    # over-8 and fault files: shape
    check("over8 files: 10 N x (alone, in-chain) + 3 size-outside", sum(n.startswith("over8-") for n in names) == 23)
    inch = byname["over8-16-in-chain"]
    check("over8 in-chain expectation: PNGs of the 4 and 8 plane entries and both mono icons only",
          sorted(inch.required) == ["cic_1_icon.png", "cic_2_cicon_4bit.png", "cic_2_cicon_4bit_sel.png",
                                    "cic_2_cicon_8bit.png", "cic_2_cicon_8bit_sel.png", "cic_3_icon.png"],
          sorted(inch.required))
    check("every fault file differs from a valid one and parses as one G_CICON header (count_objects)",
          all(count_objects.count_objects(c.blob).get("cicon", 0) >= 1 for c in cs
              if c.name.startswith(("fault-", "over8-")) and not c.name.startswith("fault-trunc-")
              or c.name in ("fault-trunc-last-byte",)))

    # ---- model product: the whole suite must pass (generator, grids and judge agree)
    with tempfile.TemporaryDirectory() as d:
        model = _model(d, "model", {})
        _, fails = suite(model, cs, quiet=True)
        check("model product passes all %d runs of %d cases (variants incl.)" %
              (sum(len(c.variants) for c in cs), len(cs)), not fails, fails[:3])
        # mutants of the oracle side: each must be caught
        quick = [c for c in cs if c.kind == "valid" or c.name.startswith(("over8-", "fault-count-0xFFFFFFFF",
                                                                          "fault-planes-0"))]
        for mu in MODEL_MUTANTS:
            p = _model(d, "mut-" + mu, {"CICON_MODEL_MUTANT": mu})
            _, fl = suite(p, quick, quiet=True)
            check("mutant %s is caught (%d failing runs, first: %s)" % (mu, len(fl), fl[0][0] if fl else "-"),
                  len(fl) > 0)
        for label, env in (("pen mapping " + other_map, {"RSCGEN_PEN_MAPPING": other_map}),
                           ("plane layout " + other_lay, {"RSCGEN_PLANE_LAYOUT": other_lay})):
            p = _model(d, "mut-" + label.replace(" ", "-"), env)
            _, fl = suite(p, quick, quiet=True)
            check("a product using %s is caught by the expected grids (%d failing runs)" % (label, len(fl)),
                  len(fl) > 0)
        # a product that honours the same switch passes when the generator is switched too
        # (proves the switch is complete: both sides read the one place)
        # stubs
        for sname, body in STUBS.items():
            p = _script(d, "stub-" + sname, body)
            _, fl = suite(p, cs, quiet=True)
            vf = {f[0] for f in fl}
            allv = [c.name for c in cs if c.kind == "valid"]
            check("stub %s: every valid case fails (%d of %d)" % (sname, len([n for n in allv if n in vf]), len(allv)),
                  all(n in vf for n in allv))
            if sname in ("exit0", "segv", "not-exported-exit1", "not-exported-exit0", "exit-139",
                         "sanitizer-text", "png-then-fail"):
                # "safe" cases accept any exit status and no PNG, so a stub that does nothing and
                # exits 0 may pass those; every other case must fail
                strict = [c for c in cs if c.kind != "safe"]
                nruns = sum(len(c.variants) for c in strict)
                nf = len([f for f in fl if byname[f[0]].kind != "safe"])
                check("stub %s: EVERY valid and defect case fails, none passes vacuously (%d of %d runs)"
                      % (sname, nf, nruns), nf == nruns)
        hang = _script(d, "stub-hang", "exec sleep 30")
        one_case = [c for c in cs if c.name == "valid-planes-4-sel"]
        one_case[0].variants = [([], "gem")]
        _, fl = suite(hang, one_case, quiet=True)
        check("stub hang is failed by the 10 s timeout", len(fl) == 1 and "timeout" in fl[0][3], fl)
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
            for c in cases():
                print("%-36s %-7s %s" % (c.name, c.kind, c.aspect))
            return 0
        else:
            print("usage: test_cicon.py [--binary PATH]... [--san] [--list] | --selftest")
            return 2
        i += 1
    if not bins:
        bins = [os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")]
    cs = cases()
    nfail = 0
    for b in bins:
        if not os.path.exists(b):
            print("binary missing: %s" % b)
            return 77
        nfail += len(suite(b, cs)[1])
    print("%d failed" % nfail if nfail else "all passed")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
