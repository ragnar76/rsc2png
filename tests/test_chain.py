"""T-0034 checks: no-PNG exit code (F1, T-0032), loop stop at the output limit (L1, T-0032) and a
repeated plane count in a chain of colour icon entries (F3, T-0033). SPEC.md section 5.

  test_chain.py [--san]       cases against build/rsc2png (or the sanitizer binary), plus the
                              L1 cases on scratch -DPNG_LIMIT builds of src/ (not with --san)
  test_chain.py --selftest    oracle consistency, stubs (exit 0 without output, SIGSEGV, ...,
                              hang) must fail every case
  test_chain.py --mutants     nine deliberate bugs of src/ in scratch copies (never the
                              tree), each must make at least one case fail
Exit 0 all passed, 1 a case failed, 77 binary or compiler missing (reason = last line).

Independent of rsrc/ and pal/ (generator files only). Every product call runs under a 10 s
timeout as `binary -o OUT cic.rsc` in a fresh directory (stem "cic", so PNGs are
cic_<object index>_<type>.png; object 0 is the root box).

What is expected (SPEC.md section 5, P-0013, P-0014):
  * a repeated plane count in the chain of one G_CICON object is an entry-level defect: the
    entry and its selected image are skipped with the message
    'rsc2png: colour icon object <idx>: entry <n> repeats the plane count <p> of an earlier
    entry, entry skipped' (entry number 1-based), the other entries are exported, exit 1; the
    first entry is written and not overwritten; an invalid entry (planes 0 or above 8) does
    not reserve its plane count; the plane counts are per object;
  * exit 0 only if no defect was reported and at least one PNG was written; a file without any
    PNG and without a defect message gets exactly one line
    'rsc2png: '<file>': no PNG written, nothing exportable' and exit 1; with a defect message
    there is no second 'nothing exportable' line; object-less files keep their old message;
  * after a refusal by the output limit the loop stops: one message, not one per entry.
The expected PNG sets and pixels come from the generator layout (tests/rscgen_cicon.py), never
from product output; count_objects.count_png is only a cross-check where it can count.

Cases (name prefix = what is covered):
  f1-*       exit code and messages when nothing is exported (count-0 G_CICON alone, with a mono
             icon, only defective objects of every kind, object-less and empty files)
  f3-*       repeated plane counts (chains, several objects, invalid entries, 17 and 33 planes)
  twin-*     the PNG bytes of a file with a repeated entry equal those of the file without it
  l1-*       -DPNG_LIMIT=1 / 2 scratch builds: exactly one message, loop stops
"""
import concurrent.futures
import glob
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

import count_objects  # noqa: E402
import pngcmp  # noqa: E402
import rscgen_broken as rb  # noqa: E402
import rscgen_cicon as g  # noqa: E402
import rscgen_objs as ob  # noqa: E402

TIMEOUT = 10
SAN_TEXT = (b"Sanitizer", b"runtime error", b"==ERROR")
INV = "rsc2png: colour icon object %d: entry %d has %d planes (1 to 8 are supported), entry skipped"
REP = ("rsc2png: colour icon object %d: entry %d repeats the plane count %d of an earlier entry, "
       "entry skipped")
F1 = "rsc2png: '{F}': no PNG written, nothing exportable"
OLD_NOOBJ = "rsc2png: '{F}': no exportable images or icons found"
OLD_SHORT = "rsc2png: '{F}': file is shorter than the 36-byte header"


# ------------------------------------------------------------------ generator helpers

def mk_entry(n, sel, h, first):
    """Entry with n planes. The first occurrence of a plane count has the default grids, a
    repeat has DIFFERENT grids (normal and selected), so an overwrite is visible. n outside
    1..8 gives an invalid entry with filler data."""
    if n < 1 or n > 8:
        return g.Entry(n)
    if first:
        return g.entry_n(n, 16, sel, h)
    pix = g.sel_pix_of(g.default_pix(n, 16, h), n)
    mask = g.make_mask(pix, n, "b")
    if sel is None:
        return g.Entry(n, pix, mask)
    sp = g.sel_pix_of(pix, n)
    return g.Entry(n, pix, mask, sp, g.make_mask(sp, n, "a"))


def mk_chain(spec):
    """CIcon with the entries spec = [(planes, sel), ...]; the height is that of the deepest
    valid entry (at least 4 rows). A repeated valid plane count gets different grids."""
    h = max([4] + [max(4, (1 << n) // 16) for n, _ in spec if 1 <= n <= 8])
    seen, ents = set(), []
    for n, s in spec:
        ents.append(mk_entry(n, s, h, n not in seen))
        seen.add(n)
    return g.CIcon(16, h, ents)


def S(*planes, sel="distinct"):
    """Chain spec with the same selected-image kind for all entries."""
    return [(p, sel) for p in planes]


def oracle(objs):
    """(PNG grids by name, message lines) of a file built from objs, from the generator
    layout alone: first valid entry of a plane count is exported, a repeat is skipped, an
    invalid entry does not reserve."""
    png, lines = {}, []
    for i, o in enumerate(objs):
        idx = i + 1
        if o[0] == "icon":
            png["cic_%d_icon.png" % idx] = ob.icon_expected(o[1], o[2])
            continue
        c, seen = o[1], set()
        for k, e in enumerate(c.entries[:c.count], 1):
            if not e.valid:
                lines.append(INV % (idx, k, e.planes_field))
            elif e.planes in seen:
                lines.append(REP % (idx, k, e.planes))
            else:
                seen.add(e.planes)
                for suffix, grid in e.expected(c.w, c.h, "gem"):
                    png["cic_%d_%s.png" % (idx, suffix)] = grid
    return png, lines


class Case:
    """blob: file bytes. rc: expected exit status. lines: exact stderr lines in order (str, or
    a compiled regex that must match a whole line; '{F}' stands for the input path). png:
    {name: grid} expected set, pixel-exact (None grid: name only). n: literal PNG count.
    objs: generator objects (selftest cross-check) or None. binary: 'main' or a limit tag."""

    def __init__(self, name, blob, rc, lines, png, n, objs=None, binary="main", spec=None):
        self.name, self.blob, self.rc, self.lines = name, blob, rc, lines
        self.png, self.n, self.objs, self.binary, self.spec = png, n, objs, binary, spec


def gen_case(name, objs, rc, spec_lines, n, f1=False, binary="main", lines=None):
    """Case from generator objects. spec_lines: [(kind, obj, entry, planes)] literal expected
    defect messages, kind 'rep' or 'inv'."""
    cf = g.build(objs)
    png, _ = oracle(objs)
    exp = [(REP if k == "rep" else INV) % (o, e, p) for k, o, e, p in spec_lines]
    if f1:
        exp.append(F1)
    if lines is not None:
        exp = lines
    return Case(name, cf.blob, rc, exp, png, n, objs, binary, spec_lines)


def cic(spec):
    return ("cicon", mk_chain(spec))


def cases():
    cs = []
    mono = g.mono_icon

    # ---------------------------------------------------------------- F1
    c0 = ("cicon", g.CIcon(16, 8, []))
    cs.append(gen_case("f1-count0-alone", [c0], 1, [], 0, f1=True))
    cs.append(gen_case("f1-count0-twice", [c0, ("cicon", g.CIcon(16, 8, []))], 1, [], 0, f1=True))
    cs.append(gen_case("f1-count0-with-mono", [c0, mono()], 0, [], 1))
    cs.append(gen_case("f1-mono-then-count0", [mono(1), c0], 0, [], 1))
    cs.append(gen_case("f1-9planes-alone", [cic([(9, None)])], 1, [("inv", 1, 1, 9)], 0))
    cs.append(gen_case("f1-9planes-sel-alone", [("cicon", g.CIcon(16, 4, [g.Entry(9, sel_pix=True)]))],
                       1, [("inv", 1, 1, 9)], 0))
    cs.append(gen_case("f1-count0-and-9planes", [c0, cic([(9, None)])], 1, [("inv", 2, 1, 9)], 0))
    cs.append(gen_case("f1-9planes-with-mono", [cic([(9, None)]), mono()], 1, [("inv", 1, 1, 9)], 1))
    d = [[1] * 16] * 8
    blob, _ = ob.build([("icon", d, d)])
    cs.append(Case("f1-defective-icon", rb._p32(blob, 36 + 2 * 24 + 4, 0x7FFFFFF0), 1,
                   ["rsc2png: icon object 1: icon data lies outside the file"], {}, 0))
    blob, _ = ob.build([("image", [[1] * 16] * 4, 16)])
    cs.append(Case("f1-defective-image", rb._p32(blob, 36 + 2 * 24, 0x7FFFFFF0), 1,
                   ["rsc2png: image object 1: image data lies outside the file"], {}, 0))
    cs.append(Case("f1-objectless", ob.object_less(), 1, [OLD_NOOBJ], {}, 0))
    cs.append(Case("f1-no-objects-built", ob.build([])[0], 1, [OLD_NOOBJ], {}, 0))
    cs.append(Case("f1-empty-file", b"", 1, [OLD_SHORT], {}, 0))

    # ---------------------------------------------------------------- F3
    def f3(name, objs, reps, n, rc=1):
        cs.append(gen_case("f3-" + name, objs, rc, reps, n))

    f3("4-4-sel", [cic(S(4, 4))], [("rep", 1, 2, 4)], 2)
    f3("4-8-4-8-sel", [cic(S(4, 8, 4, 8))], [("rep", 1, 3, 4), ("rep", 1, 4, 8)], 4)
    f3("4-4-4-sel", [cic(S(4, 4, 4))], [("rep", 1, 2, 4), ("rep", 1, 3, 4)], 2)
    f3("8-8-8-sel", [cic(S(8, 8, 8))], [("rep", 1, 2, 8), ("rep", 1, 3, 8)], 2)
    f3("4-4-nosel", [cic(S(4, 4, sel=None))], [("rep", 1, 2, 4)], 1)
    f3("1to8-twice-sel", [cic(S(*list(range(1, 9)) * 2))],
       [("rep", 1, 8 + k, k) for k in range(1, 9)], 16)
    f3("4nosel-4sel-no-sel-png", [cic([(4, None), (4, "distinct")])], [("rep", 1, 2, 4)], 1)
    f3("4sel-4nosel", [cic([(4, "distinct"), (4, None)])], [("rep", 1, 2, 4)], 2)
    f3("4-4-samemask", [cic([(4, "samemask"), (4, "samemask")])], [("rep", 1, 2, 4)], 2)
    f3("9-4", [cic(S(9, 4))], [("inv", 1, 1, 9)], 2)
    f3("9-4-4", [cic(S(9, 4, 4))], [("inv", 1, 1, 9), ("rep", 1, 3, 4)], 2)
    f3("0-4-4", [cic(S(0, 4, 4))], [("inv", 1, 1, 0), ("rep", 1, 3, 4)], 2)
    f3("4-9-4", [cic(S(4, 9, 4))], [("inv", 1, 2, 9), ("rep", 1, 3, 4)], 2)
    f3("9-4-9-4", [cic(S(9, 4, 9, 4))],
       [("inv", 1, 1, 9), ("inv", 1, 3, 9), ("rep", 1, 4, 4)], 2)
    # 17 and 33 planes: the product masks the plane count with 15, so only these catch an
    # implementation that lets an invalid entry reserve its (masked) plane count 1
    f3("17-1", [cic(S(17, 1))], [("inv", 1, 1, 17)], 2)
    f3("33-1-1", [cic(S(33, 1, 1))], [("inv", 1, 1, 33), ("rep", 1, 3, 1)], 2)
    f3("16-8-8", [cic(S(16, 8, 8))], [("inv", 1, 1, 16), ("rep", 1, 3, 8)], 2)
    f3("two-objects-4-4", [cic(S(4)), cic(S(4))], [], 4, rc=0)
    f3("two-objects-nosel-4-4", [cic(S(4, sel=None)), cic(S(4, sel=None))], [], 2, rc=0)
    f3("objects-44-44-4", [cic(S(4, 4)), cic(S(4, 4)), cic(S(4))],
       [("rep", 1, 2, 4), ("rep", 2, 2, 4)], 6)
    f3("mono-44-mono", [mono(0), cic(S(4, 4)), mono(1)], [("rep", 2, 2, 4)], 4)
    f3("mono-and-1-1", [mono(0), cic(S(1, 1, sel=None))], [("rep", 2, 2, 1)], 2)

    # ---------------------------------------------------------------- twins (byte compare)
    return cs


def twin_pairs():
    """(name, repeated file, plain file): the PNGs of the first must equal the PNGs of the
    second byte for byte (the chain size follows the deepest entry: 4 rows for [4], 16 rows for
    [4,8], so each pair has the same height)."""
    return [("twin-4-4-vs-single-4", [cic(S(4, 4))], [cic(S(4))]),
            ("twin-4-8-4-8-vs-4-8", [cic(S(4, 8, 4, 8))], [cic(S(4, 8))]),
            ("twin-9-4-4-vs-9-4", [cic(S(9, 4, 4))], [cic(S(9, 4))])]


# ------------------------------------------------------------------ limit cases (scratch builds)

def limit_cases():
    stop = [cic([(4, "distinct")]), ("cicon", g.CIcon(16, 4, [g.Entry(9)])), g.mono_icon()]
    cs = []
    lim = "rsc2png: output limit of %d PNG files reached, remaining objects skipped " \
          "\\(first skipped: '.*%s'\\)"

    def add(name, tag, nlim, objs, first_skipped, n):
        png, _ = oracle(objs)
        keep = {k: v for k, v in sorted(png.items())}
        # only the first n PNGs in write order are expected: objects in order, normal image
        # before its selected image of an entry
        order = []
        for i, o in enumerate(objs):
            if o[0] == "icon":
                order.append("cic_%d_icon.png" % (i + 1))
            else:
                for e in o[1].entries:
                    for suffix, _g in e.expected(o[1].w, o[1].h, "gem"):
                        order.append("cic_%d_%s.png" % (i + 1, suffix))
        want = {k: keep[k] for k in order[:n]}
        cs.append(Case(name, g.build(objs).blob, 1,
                       [re.compile(lim % (nlim, re.escape(first_skipped)))], want, n, objs, tag))

    # stop.rsc: valid chain with a selected image, a 9-plane object, a mono icon. The refusal
    # comes at the selected image; the later defect message must not appear (loop stops)
    add("l1-stop-rsc-limit1", "limit1", 1, stop, "cic_1_cicon_4bit_sel.png", 1)
    add("l1-50-objects-limit2", "limit2", 2, [cic([(4, "distinct")]) for _ in range(50)],
        "cic_2_cicon_4bit.png", 2)
    add("l1-8-depths-limit2", "limit2", 2, [cic(S(1, 2, 3, 4, 5, 6, 7, 8))],
        "cic_1_cicon_2bit.png", 2)
    add("l1-50-mono-limit2", "limit2", 2, [g.mono_icon(i) for i in range(50)], "cic_3_icon.png", 2)
    return cs


# ------------------------------------------------------------------ running and judging

def run_case(binary, blob):
    """dict(rc, lines, raw {name: bytes}, grids {name: grid}, timeout, path)."""
    binary = os.path.abspath(binary)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "cic.rsc")
        with open(path, "wb") as f:
            f.write(blob)
        out = os.path.join(d, "out")
        try:
            p = subprocess.run([binary, "-o", out, path], cwd=d, capture_output=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return dict(rc=None, err=b"", raw={}, grids={}, timeout=True, path=path)
        raw, grids = {}, {}
        for q in glob.glob(os.path.join(d, "**", "*.png"), recursive=True):
            name = os.path.basename(q)
            with open(q, "rb") as f:
                raw[name] = f.read()
            try:
                grids[name] = pngcmp.load_rgba(q)
            except Exception as e:  # noqa: BLE001 - a broken PNG is a finding, not a crash
                grids[name] = "unreadable PNG: %s" % e
        return dict(rc=p.returncode, err=p.stderr, raw=raw, grids=grids, timeout=False, path=path)


def crash(r):
    """Text if the run is not an orderly run (timeout, signal, sanitizer), else None."""
    if r["timeout"]:
        return "timeout after %d s" % TIMEOUT
    if r["rc"] < 0 or r["rc"] >= 128:
        return "killed by signal / exit status %d" % r["rc"]
    if any(t in r["err"] for t in SAN_TEXT):
        return "sanitizer report: %r" % r["err"][:160]
    return None


def judge(case, r):
    """(verdict, detail)."""
    bad = crash(r)
    if bad:
        return "FAIL", bad
    if r["rc"] != case.rc:
        return "FAIL", "exit %d, expected %d (stderr %r)" % (r["rc"], case.rc, r["err"][:200])
    got = r["err"].decode("latin-1").splitlines()
    want = case.lines
    if len(got) != len(want):
        return "FAIL", "%d stderr lines, expected %d: %r" % (len(got), len(want), r["err"][:300])
    for gl, wl in zip(got, want):
        ok = wl.fullmatch(gl) if hasattr(wl, "fullmatch") else gl == wl.replace("{F}", r["path"])
        if not ok:
            return "FAIL", "stderr line %r, expected %r" % (gl, getattr(wl, "pattern", wl))
    names = set(r["grids"])
    if names != set(case.png):
        return "FAIL", "PNG names differ: missing %s, extra %s" % (
            sorted(set(case.png) - names)[:5], sorted(names - set(case.png))[:5])
    if len(names) != case.n:
        return "FAIL", "%d PNGs, expected %d" % (len(names), case.n)
    for name, grid in case.png.items():
        if isinstance(r["grids"][name], str):
            return "FAIL", "%s: %s" % (name, r["grids"][name])
        d = pngcmp.diff(r["grids"][name], grid)
        if d:
            return "FAIL", "%s: %s" % (name, d)
    return "PASS", ""


def judge_twin(r1, r2, want_names):
    """want_names: PNG names the plain file must give (from the generator). Both PNG sets must
    be readable PNGs with exactly these names (so empty or garbage output never matches)."""
    for r in (r1, r2):
        bad = crash(r)
        if bad:
            return "FAIL", bad
        if set(r["grids"]) != want_names or any(isinstance(v, str) for v in r["grids"].values()):
            return "FAIL", "PNG set %s, expected readable %s" % (sorted(r["grids"]), sorted(want_names))
    if set(r1["raw"]) != set(r2["raw"]) or not r1["raw"]:
        return "FAIL", "PNG names differ: %s vs %s" % (sorted(r1["raw"]), sorted(r2["raw"]))
    for k in sorted(r1["raw"]):
        if r1["raw"][k] != r2["raw"][k]:
            return "FAIL", "%s differs byte-wise" % k
    return "PASS", ""


def compile_product(srcdir, out, defs=()):
    """Scratch build of srcdir/*.c. Returns None or a reason text."""
    cc = os.environ.get("CC", "gcc")
    try:
        cf = subprocess.run(["pkg-config", "--cflags", "libpng"], capture_output=True, text=True,
                            timeout=60).stdout.split()
        lf = subprocess.run(["pkg-config", "--libs", "libpng"], capture_output=True, text=True,
                            timeout=60).stdout.split()
        srcs = sorted(glob.glob(os.path.join(srcdir, "*.c")))
        p = subprocess.run([cc, "-std=c99", "-w"] + list(defs) + cf + srcs + ["-o", out] + lf,
                           capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "no compiler: %s" % e
    return None if p.returncode == 0 else "compile failed: %s" % p.stderr[-300:]


def suite(bins, cs, tw, workers=8):
    """bins: {tag: path}. Returns (npass, [(name, detail)])."""
    fails, npass = [], 0

    def one(c):
        return c.name, judge(c, run_case(bins[c.binary], c.blob))

    def two(t):
        name, a, b = t
        return name, judge_twin(run_case(bins["main"], g.build(a).blob),
                                run_case(bins["main"], g.build(b).blob), set(oracle(b)[0]))

    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, [c for c in cs if c.binary in bins]))
        res += list(ex.map(two, tw))
    for name, (v, detail) in res:
        if v == "PASS":
            npass += 1
        else:
            fails.append((name, detail))
    return npass, fails


def report(label, npass, fails):
    for name, detail in fails[:6]:
        print("FAIL  %s %s: %s" % (label, name, detail))
    if len(fails) > 6:
        print("  ... %d more failures" % (len(fails) - 6))
    print("%s: %d pass, %d fail" % (label, npass, len(fails)))


# ------------------------------------------------------------------ mutants of src/ (scratch)

# (name, file, old text, new text, needs limit builds)
MUTANTS = [
    ("1 duplicate check removed", "cicon_export.c",
     "if ((*seen & bit) != 0) {", "if (0) {", False),
    ("2 invalid entry reserves its plane count", "cicon_export.c",
     "        if (!c.entries[k].valid)\n            continue;",
     "        if (!c.entries[k].valid) {\n            seen |= 1u << (c.entries[k].planes & 15u);\n"
     "            continue;\n        }", False),
    ("3 set kept across objects", "cicon_export.c",
     "    unsigned seen = 0;\n    int rc = 0;", "    static unsigned seen = 0;\n    int rc = 0;", False),
    ("4 F1 count test is the item count", "main.c",
     "png_out_written() == 0", "r.nitems == 0", False),
    ("5 F1 also after a defect message", "main.c",
     "rc == 0 && png_out_written() == 0", "png_out_written() == 0", False),
    ("6 repeat is not an exit-code defect", "cicon_export.c",
     "            rc = -1; /* entry-level defect: the others are exported */\n            continue;",
     "            continue;", False),
    ("7 repeated entry still exported (overwrites)", "cicon_export.c",
     "            rc = -1; /* entry-level defect: the others are exported */\n            continue;",
     "            rc = -1;", False),
    ("8 object loop does not stop after the limit refusal", "main.c",
     "i < r->nitems && !png_out_refused()", "i < r->nitems", True),
    ("9 F1 line missing (exit 1 silent)", "main.c",
     "        fprintf(stderr, \"rsc2png: '%s': no PNG written, nothing exportable\\n\", opt->input);\n",
     "", False),
]


def mutants():
    if not shutil.which(os.environ.get("CC", "gcc")) or not shutil.which("pkg-config"):
        print("no C compiler or pkg-config for the scratch builds")
        return 77
    cs, tw, lc = cases(), twin_pairs(), limit_cases()
    tw = [(n, a, b) for n, a, b in tw]
    tmp = tempfile.mkdtemp(prefix="chainmut")
    bad = 0
    try:
        jobs = [("0 control (unmutated copy)", None, None, None, True)] + MUTANTS

        def one(job):
            name, fn, old, new, lim = job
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
            bins = {}
            r = compile_product(sd, os.path.join(tmp, safe, "main"))
            if r:
                return name, "BUILD " + r, None
            bins["main"] = os.path.join(tmp, safe, "main")
            if lim:
                for tag, n in (("limit1", 1), ("limit2", 2)):
                    r = compile_product(sd, os.path.join(tmp, safe, tag), ["-DPNG_LIMIT=%d" % n])
                    if r:
                        return name, "BUILD " + r, None
                    bins[tag] = os.path.join(tmp, safe, tag)
            npass, fails = suite(bins, cs + lc, tw, workers=4)
            return name, None, (npass, fails)

        with concurrent.futures.ThreadPoolExecutor(3) as ex:
            res = list(ex.map(one, jobs))
        for name, err, out in res:
            if err:
                print("FAIL  mutant %s: %s" % (name, err))
                bad += 1
                continue
            npass, fails = out
            if name.startswith("0 "):
                ok = not fails
                print("%s  %s: %d pass, %d fail%s" % ("PASS" if ok else "FAIL", name, npass, len(fails),
                                                     "" if ok else " first: %s" % (fails[:2],)))
            else:
                ok = len(fails) > 0
                print("%s  mutant %s is caught by %d case(s), first: %s" % (
                    "PASS" if ok else "FAIL", name, len(fails), fails[0][0] if fails else "-"))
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
    "exit-139": "echo e >&2; exit 139",
    "png-then-fail": 'mkdir -p "$2"; : > "$2/cic_1_cicon_4bit.png"; echo e >&2; exit 1',
    "sanitizer-text": "echo '==1==ERROR: AddressSanitizer: x' >&2; exit 1",
}


def selftest():
    bad = 0

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + str(detail)))
        bad += 0 if ok else 1

    cs, lc, tw = cases(), limit_cases(), twin_pairs()
    names = [c.name for c in cs + lc]
    check("case names are unique", len(set(names)) == len(names))
    check("generator is deterministic", [c.blob for c in cs] == [c.blob for c in cases()])
    for c in cs + lc:
        if c.objs is None:
            continue
        png, lines = oracle(c.objs)
        lit = [x for x in c.lines if isinstance(x, str) and "{F}" not in x]
        defect = [x for x in lines]
        if c.binary == "main":
            check("%s: oracle messages equal the literal list, oracle PNG count equals literal" % c.name,
                  defect == lit and len(png) == c.n, (defect, lit, len(png), c.n))
    # exit code rule: 0 only without defect lines and with a PNG
    check("expected exit codes follow the rule (0 iff no defect line and at least one PNG)",
          all((c.rc == 0) == (not [x for x in c.lines] and c.n > 0) for c in cs),
          [c.name for c in cs if (c.rc == 0) != (not c.lines and c.n > 0)])
    # repeats really differ from the first entry in the generator
    for n in range(1, 9):
        first = mk_entry(n, "distinct", max(4, (1 << n) // 16), True)
        again = mk_entry(n, "distinct", max(4, (1 << n) // 16), False)
        a, b = first.expected(16, len(first.pix), "gem"), again.expected(16, len(first.pix), "gem")
        check("planes %d: a repeated entry has other pixels than the first (normal and _sel), so an "
              "overwrite is visible" % n,
              len(a) == len(b) == 2 and all(pngcmp.diff(x[1], y[1]) for x, y in zip(a, b)))
    # cross-check with the independent counter (A1): total = number of expected PNGs
    for c in cs:
        if c.objs is None or c.binary != "main":
            continue
        try:
            cnt = count_objects.count_png(c.blob)["total"]
        except count_objects.CountError:
            continue
        check("%s: count_png total %d equals the generator's PNG count %d" % (c.name, cnt, c.n), cnt == c.n)
    # exact message texts are those of the spec
    check("message texts", INV % (1, 2, 9) == "rsc2png: colour icon object 1: entry 2 has 9 planes "
          "(1 to 8 are supported), entry skipped" and REP % (1, 3, 4) == "rsc2png: colour icon object 1: "
          "entry 3 repeats the plane count 4 of an earlier entry, entry skipped")
    check("17 and 33 planes cases exist (only they catch 'invalid entry also sets the bit')",
          {"f3-17-1", "f3-33-1-1"} <= set(names))
    check("case list: %d cases + %d limit cases + %d twin pairs" % (len(cs), len(lc), len(tw)),
          len(cs) >= 35 and len(lc) == 4 and len(tw) == 3)

    with tempfile.TemporaryDirectory() as d:
        for sname, body in STUBS.items():
            p = _script(d, "stub-" + sname, body)
            bins = {"main": p, "limit1": p, "limit2": p}
            _, fl = suite(bins, cs + lc, tw)
            total = len(cs) + len(lc) + len(tw)
            check("stub %s: every one of %d checks fails (%d did)" % (sname, total, len(fl)),
                  len(fl) == total, [n for n in names if n not in {f[0] for f in fl}][:5])
        hang = _script(d, "stub-hang", "exec sleep 30")
        one = [c for c in cs if c.name == "f3-4-4-sel"]
        _, fl = suite({"main": hang}, one, [])
        check("stub hang is failed by the 10 s timeout", len(fl) == 1 and "timeout" in fl[0][1], fl)
    print("%d selftest failure(s)" % bad if bad else "selftest passed")
    return 1 if bad else 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--mutants" in argv:
        return mutants()
    san = "--san" in argv
    if [a for a in argv if a != "--san"]:
        print("usage: test_chain.py [--san] | --selftest | --mutants")
        return 2
    main_bin = os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")
    if not os.path.exists(main_bin):
        print("binary missing: %s" % main_bin)
        return 77
    bins = {"main": main_bin}
    cs, tw = cases(), twin_pairs()
    tmp = None
    if not san:
        tmp = tempfile.mkdtemp(prefix="chainlim")
        for tag, n in (("limit1", 1), ("limit2", 2)):
            r = compile_product(os.path.join(ROOT, "src"), os.path.join(tmp, tag), ["-DPNG_LIMIT=%d" % n])
            if r:
                shutil.rmtree(tmp, ignore_errors=True)
                print("scratch build for the L1 cases not possible, L1 cases not run")
                print(r.splitlines()[0] if r else "")
                return 77
            bins[tag] = os.path.join(tmp, tag)
        cs += limit_cases()
    try:
        npass, fails = suite(bins, cs, tw)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    report(os.path.basename(main_bin), npass, fails)
    print("%d failed" % len(fails) if fails else "all passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
