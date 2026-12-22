"""AC-1 and AC-6 on the real files in rsrc/.

  check_real.py                counts: every .rsc file under rsrc/ runs under the plain binary
                               (build/rsc2png) AND the ASan/UBSan binary (build/rsc2png-san),
                               timeout 10 s each. The number of files written equals the
                               independent count_png()['total'] of tests/count_objects.py;
                               a file without exportable objects (the thgtxt files) must give
                               a message on stderr, a non-zero exit and no PNG. Both binaries
                               must give the same count. A CountError of the oracle on an
                               unmutated file is a failure.
  check_real.py --count-only   print the oracle counts (needs no product)
  check_real.py --mutate [--seed N] [--flips N] [--truncs N]
                               AC-6: truncations and byte flips of a subset of the real files
                               under the sanitizer binary. Rule: exit 0, or a non-zero exit in
                               1..127 WITH a message on stderr; never a signal, a timeout or a
                               sanitizer report. No count expectation on mutated files (the
                               oracle may raise CountError there); where the oracle can count a
                               mutated file and the product exits 0, a different PNG count is a failure.
                               A CountError (or any oracle exception) means no expectation.
                               Defaults: seed 20261222, 40 flips and 12 extra truncations per
                               file (about 450 runs, well under a minute). Raise --flips and
                               --truncs for a longer run.
  check_real.py --selftest     proves the check: stub binaries and mutants of the check logic
Files are counted, never looked up by name; every file in the output folder must carry the
PNG signature. Exit codes: 0 pass, 1 fail, 77 skipped (binary or rsrc/ missing; for --selftest also when
its stub proofs could not run, unless the judge part failed: failure wins over skip).
"""
import glob
import os
import random
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import count_objects  # noqa: E402

BIN = os.path.join(ROOT, "build", "rsc2png")
SAN = os.path.join(ROOT, "build", "rsc2png-san")
TIMEOUT = 10
SEED = 20261222
SAN_TEXT = (b"Sanitizer", b"runtime error", b"==ERROR")
PNG_SIG = b"\x89PNG\r\n\x1a\n"
ENV = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1",
           ASAN_OPTIONS="detect_leaks=1")
# subset for the mutation runs: mono icons (b&w, STMID), G_IMAGE + icons (thgfnd, thgicn, thing),
# colour icon files (colortos, big, small), chains (thing0), no objects (thgtxt)
MUT_SUBSET = ("icons/b&w/icons.rsc", "icons/STMID/ICONS.RSC", "icons/colortos/icons.rsc",
              "icons/big/icons.rsc", "icons/small/icons.rsc", "thgfnd/thgfnd.rsc",
              "thgicn/thgicn.rsc", "thing/thing.rsc", "thing/thing0.rsc",
              "thing/thingbw0.rsc", "thgtxt/thgtxt.rsc", "thgtxt/thgtxt14.rsc")
# a mutant of the check logic, for the selftest only (set REAL_CHECK_MUTANT)
MUTANT = os.environ.get("REAL_CHECK_MUTANT", "")


def rel(f):
    return os.path.relpath(f, ROOT)


def find_files():
    return sorted(f for f in glob.glob(os.path.join(ROOT, "rsrc", "**", "*"), recursive=True)
                  if f.lower().endswith(".rsc"))


def run_one(binary, path, timeout=TIMEOUT):
    """Run the product on one file. Returns dict(rc, err, files, badsig, timeout)."""
    with tempfile.TemporaryDirectory() as d:
        try:
            p = subprocess.run([binary, "-o", d, path], capture_output=True, timeout=timeout,
                               env=ENV)
        except subprocess.TimeoutExpired:
            return dict(rc=None, err=b"", files=0, badsig=0, timeout=True)
        names = [os.path.join(d, n) for n in os.listdir(d)]
        badsig = 0
        for n in names:
            with open(n, "rb") as fh:
                badsig += fh.read(8) != PNG_SIG
        return dict(rc=p.returncode, err=p.stderr, files=len(names), badsig=badsig, timeout=False)


def crash_problem(r):
    """The robustness rule shared by both modes. Returns a problem text or None."""
    if r["timeout"]:
        return "timeout"
    rc = r["rc"]
    if rc < 0 or rc >= 128:
        if MUTANT != "signal-ok":
            return "killed by signal / exit status %d" % rc
    if any(t in r["err"] for t in SAN_TEXT) and MUTANT != "san-ignored":
        return "sanitizer report %r" % r["err"][:120]
    if rc != 0 and not r["err"].strip() and MUTANT != "nomsg-ok":
        return "non-zero exit %d without a message on stderr" % rc
    if r["badsig"]:
        return "%d output file(s) without PNG signature" % r["badsig"]
    return None


def count_problem(want, r):
    """Count mode. want = oracle total. Returns a problem text or None."""
    p = crash_problem(r)
    if p:
        return p
    got = r["files"]
    if want == 0:
        # SPEC.md section 5: no exportable object gives a message and a non-zero exit
        if r["rc"] == 0 and MUTANT != "thgtxt-exit0":
            return "exit 0 for a file without objects"
        if got:
            return "%d PNG written for a file without objects" % got
        return None
    if r["rc"] != 0:
        return "exit %d, expected 0" % r["rc"]
    if got != want and not (MUTANT == "count-off-by-one" and abs(got - want) == 1):
        return "expected %d png, got %d" % (want, got)
    return None


def count_stage(files, plain, san, timeout=TIMEOUT, out=print):
    """Returns the number of failures."""
    bad = 0
    out("%-34s %6s %6s %6s  %s" % ("file", "oracle", "plain", "san", "result"))
    for f in files:
        try:
            want = count_objects.count_png(open(f, "rb").read())["total"]
        except count_objects.CountError as e:
            out("FAIL  %s: oracle CountError on an unmutated file: %s" % (rel(f), e))
            bad += 1
            continue
        res, probs = [], []
        for label, b in (("plain", plain), ("san", san)):
            r = run_one(b, f, timeout)
            res.append(r)
            p = count_problem(want, r)
            if p:
                probs.append("%s: %s" % (label, p))
        if not probs and res[0]["files"] != res[1]["files"]:
            probs.append("plain gives %d png, san gives %d" % (res[0]["files"], res[1]["files"]))
        out("%-4s  %-28s %6d %6s %6s  %s" % (
            "FAIL" if probs else "PASS", rel(f)[5:], want,
            res[0]["files"] if not res[0]["timeout"] else "-",
            res[1]["files"] if not res[1]["timeout"] else "-", "; ".join(probs) or "ok"))
        bad += bool(probs)
    return bad


def mutations(data, rng, flips, truncs):
    """Yield (label, bytes). Truncations at fixed and random lengths, then byte flips."""
    n = len(data)
    fixed = sorted({0, 1, 2, 17, 35, 36, 37, 100, n // 4, n // 2, n * 3 // 4, n - 1} & set(range(n)))
    for k in fixed:
        yield "trunc@%d" % k, data[:k]
    for _ in range(truncs):
        k = rng.randrange(n)
        yield "trunc@%d" % k, data[:k]
    for i in range(flips):
        b = bytearray(data)
        parts = []
        for _ in range(rng.choice((1, 1, 2, 4, 8))):
            # a third of the flips go into the 36-byte header, the rest anywhere
            o = rng.randrange(36) if i % 3 == 0 else rng.randrange(n)
            b[o] ^= 1 << rng.randrange(8) if rng.random() < 0.5 else rng.randrange(1, 256)
            parts.append(o)
        yield "flip@" + ",".join(map(str, parts)), bytes(b)


def mutate_stage(files, binary, seed, flips, truncs, timeout=TIMEOUT, stop_after=None, out=print,
                 count_fn=None):
    """Returns (failures, stats). A PNG count that differs from the oracle on a countable
    mutated file (product exit 0) is a failure and counted in st["disagree"] too.
    count_fn replaces the oracle (selftest only)."""
    count_fn = count_fn or count_objects.count_png
    st = dict(runs=0, exit0=0, nonzero_msg=0, fail=0, oracle_error=0, agree=0, disagree=0)
    for f in files:
        data = open(f, "rb").read()
        rng = random.Random("%s:%s" % (seed, rel(f)))
        with tempfile.TemporaryDirectory() as d:
            mp = os.path.join(d, "m.rsc")
            for label, m in mutations(data, rng, flips, truncs):
                with open(mp, "wb") as fh:
                    fh.write(m)
                r = run_one(binary, mp, timeout)
                st["runs"] += 1
                p = crash_problem(r)
                if p:
                    st["fail"] += 1
                    out("FAIL  %s %s: %s" % (rel(f), label, p))
                    if stop_after and st["fail"] >= stop_after:
                        return st["fail"], st
                    continue
                if r["rc"] == 0:
                    st["exit0"] += 1
                else:
                    st["nonzero_msg"] += 1
                try:
                    want = count_fn(m)["total"]
                except count_objects.CountError:
                    st["oracle_error"] += 1
                    continue
                except Exception:  # noqa: BLE001 - oracle limits on garbage: no expectation
                    st["oracle_error"] += 1
                    continue
                if r["rc"] == 0:
                    if r["files"] == want:
                        st["agree"] += 1
                    else:
                        st["disagree"] += 1
                        st["fail"] += 1
                        out("FAIL  %s %s: oracle %d png, product %d"
                            % (rel(f), label, want, r["files"]))
                        if stop_after and st["fail"] >= stop_after:
                            return st["fail"], st
    return st["fail"], st


def main_count():
    files = find_files()
    if not files:
        print("rsrc/ missing or empty")
        return 77
    for b in (BIN, SAN):
        if not os.path.exists(b):
            print("product binary missing: %s not built" % rel(b))
            return 77
    bad = count_stage(files, BIN, SAN)
    print("%d files, %d failed" % (len(files), bad))
    return 1 if bad else 0


def main_mutate(argv):
    def opt(name, default):
        return int(argv[argv.index(name) + 1]) if name in argv else default
    seed, flips, truncs = opt("--seed", SEED), opt("--flips", 40), opt("--truncs", 12)
    allf = find_files()
    files = [f for f in allf if os.path.relpath(f, os.path.join(ROOT, "rsrc")) in MUT_SUBSET]
    if not allf:
        print("rsrc/ missing or empty")
        return 77
    if not os.path.exists(SAN):
        print("product binary missing: build/rsc2png-san not built")
        return 77
    if len(files) != len(MUT_SUBSET):
        print("FAIL: mutation subset incomplete (%d of %d files found)" % (len(files), len(MUT_SUBSET)))
        return 1
    print("seed %d, %d flips + 12 fixed + %d random truncations per file, %d files, timeout %d s"
          % (seed, flips, truncs, len(files), TIMEOUT))
    t = time.time()
    bad, st = mutate_stage(files, SAN, seed, flips, truncs)
    print("runs %(runs)d: exit 0 %(exit0)d, non-zero with message %(nonzero_msg)d, failures %(fail)d "
          "(including %(disagree)d count differences); "
          "oracle: %(oracle_error)d CountError, %(agree)d agree" % st)
    print("runtime %.1f s" % (time.time() - t))
    return 1 if bad else 0


# ---------------------------------------------------------------- selftest

JUDGE_CASES = [  # (name, want, result, expect_problem)
    ("good", 5, dict(rc=0, err=b"", files=5, badsig=0, timeout=False), False),
    ("noop-stub", 5, dict(rc=0, err=b"", files=0, badsig=0, timeout=False), True),
    ("count+1", 5, dict(rc=0, err=b"", files=6, badsig=0, timeout=False), True),
    ("count-1", 5, dict(rc=0, err=b"", files=4, badsig=0, timeout=False), True),
    ("not-png", 5, dict(rc=0, err=b"", files=5, badsig=1, timeout=False), True),
    ("nonzero-for-objects", 5, dict(rc=1, err=b"x", files=5, badsig=0, timeout=False), True),
    ("empty-ok", 0, dict(rc=1, err=b"msg", files=0, badsig=0, timeout=False), False),
    ("empty-exit0", 0, dict(rc=0, err=b"", files=0, badsig=0, timeout=False), True),
    ("empty-exit0-msg", 0, dict(rc=0, err=b"msg", files=0, badsig=0, timeout=False), True),
    ("empty-png", 0, dict(rc=1, err=b"msg", files=1, badsig=0, timeout=False), True),
    ("empty-nomsg", 0, dict(rc=1, err=b"", files=0, badsig=0, timeout=False), True),
    ("signal", 5, dict(rc=-11, err=b"", files=0, badsig=0, timeout=False), True),
    ("signal-msg", 5, dict(rc=-11, err=b"Segmentation fault", files=0, badsig=0, timeout=False), True),
    ("exit139-msg", 5, dict(rc=139, err=b"x", files=0, badsig=0, timeout=False), True),
    ("sanitizer", 5, dict(rc=0, err=b"x: runtime error: y", files=5, badsig=0, timeout=False), True),
    ("timeout", 5, dict(rc=None, err=b"", files=0, badsig=0, timeout=True), True),
]
# robustness rule of the mutation mode (crash_problem): (name, result, expect_problem)
CRASH_CASES = [
    ("exit0", dict(rc=0, err=b"", files=3, badsig=0, timeout=False), False),
    ("exit1-msg", dict(rc=1, err=b"bad file", files=0, badsig=0, timeout=False), False),
    ("exit1-nomsg", dict(rc=1, err=b"", files=0, badsig=0, timeout=False), True),
    ("sigsegv", dict(rc=-11, err=b"", files=0, badsig=0, timeout=False), True),
    ("sigsegv-msg", dict(rc=-11, err=b"Segmentation fault", files=0, badsig=0, timeout=False), True),
    ("exit139-msg", dict(rc=139, err=b"x", files=0, badsig=0, timeout=False), True),
    ("hang", dict(rc=None, err=b"", files=0, badsig=0, timeout=True), True),
    ("asan", dict(rc=1, err=b"==1==ERROR: AddressSanitizer", files=0, badsig=0, timeout=False), True),
    ("ubsan", dict(rc=0, err=b"a.c:1: runtime error: x", files=1, badsig=0, timeout=False), True),
]
MUTANTS = ("count-off-by-one", "thgtxt-exit0", "san-ignored", "signal-ok", "nomsg-ok")


def selftest_judge():
    """The judge must give the expected verdict on every case, and each mutant of it must be
    caught by at least one case. Mutants are applied through the module global."""
    global MUTANT
    bad = 0
    saved = MUTANT
    MUTANT = ""
    for name, want, r, exp in JUDGE_CASES:
        got = count_problem(want, r) is not None
        if got != exp:
            print("FAIL  judge case %s: problem=%s, expected %s" % (name, got, exp))
            bad += 1
    for name, r, exp in CRASH_CASES:
        if (crash_problem(r) is not None) != exp:
            print("FAIL  crash case %s" % name)
            bad += 1
    print("judge: %d count cases, %d robustness cases, %d wrong" % (len(JUDGE_CASES), len(CRASH_CASES), bad))
    for m in MUTANTS:
        MUTANT = m
        caught = [n for n, w, r, e in JUDGE_CASES if (count_problem(w, r) is not None) != e]
        caught += ["crash:" + n for n, r, e in CRASH_CASES if (crash_problem(r) is not None) != e]
        print("%s mutant %-16s caught by %s" % ("ok  " if caught else "FAIL", m, caught or "NOTHING"))
        bad += not caught
    # robustness rule alone (mutation mode) is crash_problem; the same mutants cover it
    MUTANT = saved
    return bad


def _script(d, name, body):
    p = os.path.join(d, name)
    with open(p, "w") as fh:
        fh.write("#!/bin/sh\n" + body)
    os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    return p


def selftest_stubs(real):
    """End to end proof on the real files with stub binaries (in a scratch folder)."""
    files = find_files()
    if not files:
        print("e2e stub proofs skipped: rsrc/ missing")
        return 0
    bad = 0
    lines = []
    with tempfile.TemporaryDirectory() as d:
        # find the -o folder: the product is called as  BIN -o DIR FILE
        png = ("out=$2; printf '\\211PNG\\r\\n\\032\\n' > \"$out/x\"\n")
        stubs = {
            "noop": "exit 0\n",
            "png-for-thgtxt": 'case "$3" in *thgtxt*) ' + png + 'exit 0;; esac\nexec %s "$@"\n' % real,
            "segv": "kill -SEGV $$\n",
            "hang": "exec sleep 30\n",
            "exit1-nomsg": "exit 1\n",
            "san-report": 'echo "==1==ERROR: AddressSanitizer: heap-buffer-overflow" >&2\nexec %s "$@"\n' % real,
            "real": 'exec %s "$@"\n' % real,
        }
        S = {k: _script(d, k, v) for k, v in stubs.items()}
        nthg = sum("thgtxt" in f for f in files)

        def counts(stub, t=TIMEOUT):
            buf = []
            n = count_stage(files, S[stub], S[stub], t, out=buf.append)
            return n, [x for x in buf if x.startswith("FAIL")]

        n, fl = counts("real")
        lines.append("stub real (control): %d failures" % n)
        bad += n != 0
        n, fl = counts("noop")
        thg = sum("thgtxt" in x for x in fl)
        lines.append("stub noop (exit 0, no output): %d of %d files fail, %d of %d thgtxt files"
                     % (n, len(files), thg, nthg))
        bad += not (n == len(files) and thg == nthg)
        n, fl = counts("png-for-thgtxt")
        lines.append("stub png-for-thgtxt (PNG + exit 0 for thgtxt, real otherwise): %d fail, all thgtxt: %s"
                     % (n, all("thgtxt" in x for x in fl)))
        bad += not (n == nthg and all("thgtxt" in x for x in fl))
        n, fl = counts("segv")
        lines.append("stub segv, count stage: %d of %d fail" % (n, len(files)))
        bad += n != len(files)
        few = files[:2] + files[-2:]  # a hang costs the full timeout twice per file
        buf = []
        n = count_stage(few, S["hang"], S["hang"], 1, out=buf.append)
        fl = [x for x in buf if x.startswith("FAIL")]
        lines.append("stub hang (timeout 1 s), count stage, %d files: %d fail, text: %s"
                     % (len(few), n, fl[0].split("  ", 1)[1][-40:] if fl else "-"))
        bad += not (n == len(few) and all("timeout" in x for x in fl))
        sub = [f for f in files if rel(f).endswith(("thgfnd/thgfnd.rsc", "thgtxt/thgtxt.rsc"))]
        for stub, t in (("segv", TIMEOUT), ("hang", 1), ("exit1-nomsg", TIMEOUT), ("san-report", TIMEOUT)):
            buf = []
            n, st = mutate_stage(sub, S[stub], 1, 2, 1, t, stop_after=3, out=buf.append)
            lines.append("stub %s, mutation runs: caught (%d failures in %d runs)" % (stub, n, st["runs"]))
            bad += n == 0
        buf = []
        n, st = mutate_stage(sub, S["real"], 1, 2, 1, TIMEOUT, out=buf.append)
        lines.append("stub real, mutation runs (control): %d failures in %d runs" % (n, st["runs"]))
        bad += n != 0
        # count difference on countable mutated input: a stub that drops one PNG, exit 0
        _script(d, "drop1", 'out=$2\n%s "$@"; rc=$?\nif [ $rc -eq 0 ]; then '
                'f=$(ls "$out" | head -n 1); [ -n "$f" ] && rm "$out/$f"; fi\nexit $rc\n' % real)
        buf = []
        n, st = mutate_stage(sub, os.path.join(d, "drop1"), 1, 2, 1, TIMEOUT, out=buf.append)
        fl = [x for x in buf if x.startswith("FAIL")]
        lines.append("stub drop1 (one PNG removed, exit 0), mutation runs: %d failures in %d runs, "
                     "%d count differences" % (n, st["runs"], st["disagree"]))
        bad += not (n > 0 and n == st["disagree"] and all("oracle" in x and "png" in x for x in fl))

        def noexp(data):
            raise count_objects.CountError("selftest: no expectation")
        buf = []
        n, st = mutate_stage(sub, os.path.join(d, "drop1"), 1, 2, 1, TIMEOUT, out=buf.append,
                             count_fn=noexp)
        lines.append("stub drop1 with oracle CountError: %d failures, %d CountError of %d runs (no expectation)"
                     % (n, st["oracle_error"], st["runs"]))
        bad += not (n == 0 and st["disagree"] == 0 and st["oracle_error"] > 0)
    for ln in lines:
        print(ln)
    return bad


def main_selftest():
    bad = selftest_judge()
    skip = None
    if not os.path.exists(SAN):
        skip = "build/rsc2png-san missing"
    elif not find_files():
        skip = "rsrc/ missing"
    else:
        bad += selftest_stubs(SAN)
    if bad:
        print("selftest FAILED")
        return 1
    if skip:
        print("e2e stub proofs not run: " + skip)
        print("SKIPPED: judge part ok, stub proofs not run (%s)" % skip)
        return 77
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--count-only" in a:
        fs = find_files()
        for f in fs:
            print(rel(f), count_objects.count_png(open(f, "rb").read()))
        sys.exit(0 if fs else 77)
    if "--selftest" in a:
        sys.exit(main_selftest())
    if "--mutate" in a:
        sys.exit(main_mutate(a))
    sys.exit(main_count())
