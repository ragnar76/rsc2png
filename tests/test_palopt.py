"""T-0028: command-line tests of the palette option --pal/-p (SPEC.md AC-9, section 5).

  test_palopt.py [--binary PATH]... [--san] [--list]
  test_palopt.py --selftest      stub binaries (ignore option, reject option, name suffix, ...)

Exit 0 all passed, 1 a case failed, 77 product binary missing.

Synthetic inputs only (tests/rscgen.py mono icon, tests/rscgen_cicon.py colour icons with 1, 4, 8
planes and a 1/4/8 chain); no rsrc/ needed. Pixels per palette are NOT compared here (T-0016,
T-0009/test_cicon.py); only exit codes, stderr, stdout and the set of PNG file names / bytes.
Expected file names of colour files come from the generator (rscgen_cicon.expected), not from the
product. Every product call runs under a 10 s timeout; a timeout, a signal, an exit code above
127 or sanitizer / "runtime error" text on stderr FAILS the case.

Scope against other stages: test_cparse.py uses only --list-objects; test_chain.py exit codes
when nothing is exported; this file is the only one that exercises --pal / -p.
"""
import hashlib
import os
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rscgen as rg  # noqa: E402
import rscgen_cicon as g  # noqa: E402

TIMEOUT = 10
VERSION = "rsc2png 0.1.0\n"   # text before the option existed (T-0026 evidence, parent build)

_mono, _ = rg.mono_icon_rsc(rg.checker(16, 16), rg.full(16, 16))
FILES = {
    "mono": _mono,
    "c1": g.single(1).blob,
    "c4": g.single(4).blob,
    "c8": g.single(8).blob,
    "chain": g.chain_148().blob,
}
FILE_OBJS = {"c1": g.single(1), "c4": g.single(4), "c8": g.single(8), "chain": g.build([("cicon", g.chain([(1, None), (4, None), (8, None)]))])}
NAME = g.STEM + ".rsc"


def run(binary, args, key, san_dir=None):
    """Run in a scratch dir holding NAME (content FILES[key]). 'F' in args is the input file.
    Returns dict rc, out, err, pngs {name: bytes}, with rc None on timeout. PNGs are collected
    from the scratch dir and from its subdir 'o'."""
    binary = os.path.abspath(binary)
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, NAME), "wb") as f:
            f.write(FILES[key])
        argv = [binary] + [NAME if a == "F" else a for a in args]
        try:
            r = subprocess.run(argv, capture_output=True, timeout=TIMEOUT, cwd=d)
            rc, out, err = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            rc, out, err = None, b"", b"TIMEOUT"
        pngs = {}
        for sub in ("", "o"):
            p = os.path.join(d, sub)
            if os.path.isdir(p):
                for n in sorted(os.listdir(p)):
                    if n.endswith(".png"):
                        with open(os.path.join(p, n), "rb") as f:
                            pngs[os.path.join(sub, n)] = f.read()
        return {"rc": rc, "out": out, "err": err.decode("latin-1"), "pngs": pngs}


def sanbad(r):
    e = r["err"]
    return r["rc"] is None or r["rc"] < 0 or r["rc"] > 127 or "Sanitizer" in e or "runtime error" in e


def sig(r):
    return (r["rc"], r["err"], sorted((n, hashlib.sha256(b).hexdigest()) for n, b in r["pngs"].items()))


CASES = []


def expect_error(b, args, key):
    r = run(b, args, key)
    if sanbad(r):
        return "signal/timeout/sanitizer: rc=%s err=%s" % (r["rc"], r["err"][:100])
    if r["rc"] != 2:
        return "exit %s, expected 2 (args %s)" % (r["rc"], args)
    if not r["err"].strip():
        return "no message on stderr"
    if r["pngs"]:
        return "PNG written: %s" % sorted(r["pngs"])
    return None


ERR_ARGS = [
    ("unknown-foo", ["--pal", "foo", "F"]),
    ("unknown-foo-short", ["-p", "foo", "F"]),
    ("upper-GEM", ["--pal", "GEM", "F"]),
    ("upper-NVDI-short", ["-p", "NVDI", "F"]),
    ("empty-value", ["--pal", "", "F"]),
    ("path-value", ["--pal", "/x/gem.pal", "F"]),
    ("path-value-short", ["-p", "./nvdi", "F"]),
    ("last-arg-long", ["F", "--pal"]),
    ("last-arg-short", ["F", "-p"]),
    ("only-option-long", ["--pal"]),
    ("only-option-short", ["-p"]),
    ("file-as-value-long", ["--pal", "F"]),
    ("file-as-value-short", ["-p", "F"]),
    ("equals-form", ["--pal=gem", "F"]),
    ("glued-form", ["-pgem", "F"]),
    ("no-input", ["-p", "gem"]),
    ("bad-after-good", ["-p", "gem", "--pal", "bad", "F"]),
    ("bad-before-good", ["-p", "bad", "--pal", "gem", "F"]),
    ("value-is-option", ["--pal", "-o", "o", "F"]),
    ("o-then-file-as-value", ["-o", "o", "--pal", "F"]),
    ("bad-value-before-help", ["--pal", "foo", "--help"]),
    ("value-help-taken", ["--pal", "--help"]),
    ("bad-value-before-version", ["--pal", "foo", "--version"]),
    ("other-spellings", ["--palette", "gem", "F"]),
]

for _n, _a in ERR_ARGS:
    for _k in ("mono", "c8"):
        def _mk(a, k):
            return lambda b: expect_error(b, a, k)
        _f = _mk(_a, _k)
        _f.__name__ = "error-%s-%s" % (_n, _k)
        CASES.append((_f.__name__, _f))


def names(r):
    return sorted(r["pngs"])


def mono_unchanged(b):
    base = run(b, ["-o", "o", "F"], "mono")
    if sanbad(base) or base["rc"] != 0 or len(base["pngs"]) != 1:
        return "baseline failed: rc=%s pngs=%d err=%s" % (base["rc"], len(base["pngs"]), base["err"][:100])
    for args in (["-p", "gem"], ["--pal", "gem"], ["-p", "nvdi"], ["--pal", "nvdi"],
                 ["-p", "nvdi", "--pal", "gem"], ["--pal", "gem", "-p", "nvdi"],
                 ["-p", "gem", "-p", "nvdi", "--pal", "gem"]):
        r = run(b, args + ["-o", "o", "F"], "mono")
        if sanbad(r) or sig(r) != sig(base):
            return "%s differs from no option: rc=%s err=%r names=%s" % (args, r["rc"], r["err"][:60], names(r))
    if base["err"]:
        return "stderr not empty without option: %r" % base["err"]
    return None


CASES.append(("mono-unchanged-by-option", mono_unchanged))


def last_wins(b):
    for key in ("mono", "c8", "chain"):
        ref = run(b, ["-o", "o", "F"], key)
        for args in (["-p", "nvdi", "--pal", "gem"], ["--pal", "gem", "-p", "nvdi"],
                     ["-p", "gem", "-p", "gem"], ["--pal", "nvdi", "--pal", "nvdi"]):
            r = run(b, args + ["-o", "o", "F"], key)
            if sanbad(r) or r["rc"] != 0 or r["err"]:
                return "%s %s: rc=%s err=%r" % (key, args, r["rc"], r["err"][:80])
            if names(r) != names(ref) or not names(r):
                return "%s %s: file list %s vs %s" % (key, args, names(r), names(ref))
    return None


CASES.append(("last-one-wins-accepted", last_wins))


def equivalence(b):
    """-p and --pal give identical results (all bytes), for both values and on colour files."""
    for key in ("mono", "c1", "c4", "c8", "chain"):
        for v in ("gem", "nvdi"):
            a = run(b, ["-p", v, "-o", "o", "F"], key)
            c = run(b, ["--pal", v, "-o", "o", "F"], key)
            if sanbad(a) or a["rc"] != 0 or sig(a) != sig(c) or not a["pngs"]:
                return "%s %s: -p and --pal differ (rc %s/%s)" % (key, v, a["rc"], c["rc"])
    return None


CASES.append(("short-long-equivalent", equivalence))


def default_is_gem(b):
    for key in ("mono", "c1", "c4", "c8", "chain"):
        d = run(b, ["-o", "o", "F"], key)
        g_ = run(b, ["--pal", "gem", "-o", "o", "F"], key)
        if sanbad(d) or d["rc"] != 0 or not d["pngs"] or sig(d) != sig(g_):
            return "%s: default differs from --pal gem (rc %s/%s)" % (key, d["rc"], g_["rc"])
    return None


CASES.append(("default-equals-gem", default_is_gem))


def name_sets(b):
    """File names with gem equal those with nvdi (no palette suffix) and equal the generator's
    expected names; one case per colour file, 1/4/8 planes and the chain."""
    for key in ("c1", "c4", "c8", "chain"):
        want = sorted(g.expected(FILE_OBJS[key], "gem"))
        sets = {}
        for v in ("gem", "nvdi"):
            r = run(b, ["--pal", v, "-o", "o", "F"], key)
            if sanbad(r) or r["rc"] != 0 or r["err"]:
                return "%s %s: rc=%s err=%r" % (key, v, r["rc"], r["err"][:80])
            sets[v] = sorted(os.path.basename(n) for n in r["pngs"])
        if sets["gem"] != sets["nvdi"]:
            return "%s: names differ gem %s nvdi %s" % (key, sets["gem"], sets["nvdi"])
        if sets["gem"] != want:
            return "%s: names %s, generator expects %s" % (key, sets["gem"], want)
    return None


CASES.append(("colour-file-names-equal", name_sets))


def help_text(b):
    r = run(b, ["--help"], "mono")
    t = r["out"].decode("latin-1")
    if sanbad(r) or r["rc"] != 0:
        return "rc=%s" % r["rc"]
    for w in ("--pal", "-p", "gem", "nvdi"):
        if w not in t:
            return "help lacks %r" % w
    if r["pngs"]:
        return "PNG written"
    for args in (["-p", "nvdi", "--help"], ["--help", "--pal", "foo"], ["--help", "-p"]):
        r2 = run(b, args, "mono")
        if sanbad(r2) or r2["rc"] != 0 or r2["out"] != r["out"]:
            return "%s: rc=%s or help text differs" % (args, r2["rc"])
    return None


CASES.append(("help-names-option-and-values", help_text))


def version_text(b):
    for args in (["--version"], ["-p", "nvdi", "--version"], ["--version", "--pal", "foo"]):
        r = run(b, args, "mono")
        if sanbad(r) or r["rc"] != 0 or r["out"].decode("latin-1") != VERSION or r["pngs"]:
            return "%s: rc=%s out=%r" % (args, r["rc"], r["out"][:40])
    return None


CASES.append(("version-unchanged", version_text))


def suite(b, quiet=False, only=None):
    fails = []
    for name, fn in CASES:
        if only and name not in only:
            continue
        try:
            msg = fn(b)
        except Exception as e:  # a case that cannot run is a failure
            msg = "exception %r" % (e,)
        if msg:
            fails.append((name, msg))
            if not quiet:
                print("FAIL  %s: %s" % (name, msg))
        elif not quiet:
            print("PASS  %s" % name)
    return len([1 for n, _ in CASES if not only or n in only]), fails


def stub(d, name, body):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write("#!/bin/sh\n" + body + "\n")
    os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    return p


def selftest(real):
    bad = 0
    d = tempfile.mkdtemp(prefix="palopt-self-")

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + str(detail)))
        bad += 0 if ok else 1
    names_ = [n for n, _ in CASES]
    check("case names unique (%d cases)" % len(names_), len(set(names_)) == len(names_))
    n_ok, fl = suite(real, quiet=True)
    check("real binary passes", not fl, fl[:2])
    strip = ('real=%s; out=""\n'
             'while [ $# -gt 0 ]; do case "$1" in -p|--pal) shift; [ $# -gt 0 ] && shift;; '
             '*) out="$out \'$1\'"; shift;; esac; done\n' % real)
    stubs = {
        # ignores the option and its value: --pal foo exits 0
        "ignores-option": (strip + 'eval "exec $real $out"', ["error-unknown-foo-mono", "error-last-arg-long-mono",
                                                               "error-bad-before-good-c8"]),
        # takes the option nowhere: exit 2 for everything with --pal/-p
        "rejects-option": ('for a in "$@"; do case "$a" in -p|--pal) echo "bad" >&2; exit 2;; esac; done\n'
                           'exec %s "$@"' % real, ["last-one-wins-accepted", "short-long-equivalent"]),
        # accepts any value, otherwise behaves like the product
        "accepts-any-value": ('a=""; for x in "$@"; do a="$a $x"; done\n' + strip + 'eval "exec $real $out"',
                              ["error-upper-GEM-mono"]),
        "exit0-no-output": ("exit 0", ["help-names-option-and-values", "default-equals-gem"]),
        "sigsegv": ("kill -SEGV $$", ["error-unknown-foo-mono"]),
        "hang": ("sleep 5", ["error-unknown-foo-mono"]),
        "sanitizer-text": ("echo 'runtime error: x' >&2; exit 2", ["error-unknown-foo-mono"]),
    }
    global TIMEOUT
    for sname, (body, must) in stubs.items():
        p = stub(d, "stub-" + sname, body)
        old = TIMEOUT
        if sname == "hang":
            TIMEOUT = 1
        try:
            n, fl = suite(p, quiet=True, only=must if sname in ("hang", "sigsegv", "sanitizer-text") else None)
        finally:
            TIMEOUT = old
        failed = [x for x, _ in fl]
        miss = [m for m in must if m not in failed]
        check("stub %s fails (%d of %d cases), required failures present" % (sname, len(fl), n), not miss, miss)
    # name suffix stub: renames the PNGs written with nvdi (palette suffix in the file name)
    body = ('real=%s; pal=gem; prev=""; for a in "$@"; do [ "$prev" = -p ] || [ "$prev" = --pal ] && pal=$a; prev=$a; done\n'
            '"$real" "$@"; rc=$?\nif [ "$pal" = nvdi ]; then for f in o/*.png *.png; do [ -f "$f" ] && '
            'mv "$f" "${f%%.png}_nvdi.png"; done; fi\nexit $rc' % real)
    p = stub(d, "stub-suffix", body)
    n, fl = suite(p, quiet=True)
    check("stub nvdi-name-suffix fails", any(x in ("colour-file-names-equal", "mono-unchanged-by-option") for x, _ in fl), fl)
    import shutil
    shutil.rmtree(d, ignore_errors=True)
    print("%d selftest failure(s)" % bad if bad else "selftest passed")
    return 1 if bad else 0


def main(argv):
    bins, san, i, st = [], False, 0, False
    while i < len(argv):
        if argv[i] == "--binary" and i + 1 < len(argv):
            bins.append(argv[i + 1])
            i += 1
        elif argv[i] == "--san":
            san = True
        elif argv[i] == "--selftest":
            st = True
        elif argv[i] == "--list":
            for n, _ in CASES:
                print(n)
            return 0
        else:
            print("usage: test_palopt.py [--binary PATH]... [--san] [--list] | --selftest")
            return 2
        i += 1
    if not bins:
        bins = [os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")]
    if st:
        if not os.path.exists(bins[0]):
            print("binary missing: %s" % bins[0])
            return 77
        return selftest(os.path.abspath(bins[0]))
    nfail = 0
    for b in bins:
        if not os.path.exists(b):
            print("binary missing: %s" % b)
            return 77
        n, fl = suite(b, quiet=True)
        for name, msg in fl:
            print("FAIL  %s: %s" % (name, msg))
        print("%s: %d cases, %d failed" % (b, n, len(fl)))
        nfail += len(fl)
    print("%d failed" % nfail if nfail else "all passed")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
