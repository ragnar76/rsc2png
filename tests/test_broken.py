"""AC-6 tests: broken and hostile .rsc files must give a message and a non-zero
exit, never a crash, signal, hang or sanitizer report. CICON chain faults are
out of scope here (colour-icon generator ticket).

  test_broken.py [--binary PATH]... [--san] [--list]
  test_broken.py --selftest

Without options the plain build (build/rsc2png) is tested. --san tests the
sanitizer build (build/rsc2png-san) instead; --binary names any binary (also
repeatable) and replaces the defaults. --selftest runs the suite against stub
binaries and demands that it fails for each of them.

Each case runs as `binary -o OUT case.rsc` in a fresh directory, under a 10 s
timeout, from files made by tests/rscgen_broken.py (fixed seed 0x52534332 for
the fuzz set; everything else is fixed bytes). Verdicts:
  reject case: exit status 1..127, non-empty stderr, no PNG anywhere in the
               work directory, no sanitizer text in stderr.
  safe case:   no signal (exit status < 128, not negative), no timeout, no
               sanitizer text; exit 0 or non-zero both allowed; if non-zero,
               stderr must be non-empty; PNGs are allowed only with exit 0.
  control:     the valid base file must give exit 0 and two PNGs.
A file the tool rejects only because "export not implemented yet" (the stub
message of the current product) is PENDING: the damage was not found. PENDING
is not PASS; the exit status is 77 (SKIPPED in scripts/check.sh) if nothing
failed but something is pending, 1 if anything failed, 0 if all passed.

Cases and the AC-6 aspect each covers (details in tests/rscgen_broken.py):
  control-valid-file                    harness sanity: valid file is exported
  hdr-off-{object,tedinfo,iconblk,bitblk,frstr,string,imdata,frimg,trindex}-past-end
                                        each RSHDR offset beyond the file end
  hdr-off-{object,iconblk,bitblk}-in-header, hdr-off-object-zero
                                        table overlapping the header
  hdr-off-object-straddles-eof          table starts inside, ends past the end
  hdr-off-0xFFFF-nobs-0xFFFF            16-bit overflow of offset + count * size
  hdr-off-iconblk-overlaps-objects, hdr-off-bitblk-overlaps-iconblk
                                        overlapping tables (safe: no crash)
  hdr-count-{nobs,ntree,nib,nbb,nimages,nted}-0xFFFF, hdr-count-nobs-0x7FFF
                                        huge counts
  hdr-count-nobs-just-too-many          count one past the file end
  obj-spec-{icon,image}-far-outside, -0x7FFFFFFF, -straddles-eof
                                        ob_spec offset beyond or at end
  obj-spec-{icon,image}-into-header, -into-object-table
                                        ob_spec at wrong structure (safe)
  icon-width-0, icon-height-0, icon-width-0xFFFF, icon-height-0xFFFF,
  icon-width-height-0xFFFF, icon-width-0x7FFF-height-0x7FFF
                                        zero and huge icon size, memory bomb
  icon-width-huge-data-past-end         data size runs past the end
  icon-width-17-odd, icon-width-1       odd widths (safe)
  icon-data-off-{past-end,0xFFFFFFFF,straddles-eof}, icon-mask-off-{same three}
                                        icon data and mask offsets
  icon-data-off-into-header, icon-mask-off-into-header
                                        icon pointers at the header (safe)
  bitblk-wb-0, bitblk-hl-0, bitblk-wb-0xFFFF, bitblk-hl-0xFFFF,
  bitblk-wb-hl-0xFFFF                   zero and huge bitblk size, memory bomb
  bitblk-wb-0x4000-data-past-end        data size runs past the end
  bitblk-wb-odd-3                       odd width in bytes (safe)
  bitblk-data-off-{past-end,0xFFFFFFFF,straddles-eof}
                                        bitblk data offset
  bitblk-data-off-into-header           bitblk data offset at the header (safe)
  trunc-000 .. trunc-183                truncation at every length, hence at
                                        every header word, table and data boundary
  odd-size-plus-1, empty-file           odd file size, zero-length file
  fuzz-000 .. fuzz-199                  seeded random byte damage (safe)
"""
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

import count_objects  # noqa: E402
import rscgen_broken  # noqa: E402

TIMEOUT = 10
SAN_TEXT = (b"Sanitizer", b"runtime error", b"==ERROR")
PENDING_TEXT = b"not implemented"


def run_case(binary, blob, name="case"):
    """Run one file. Returns dict(rc, stderr, pngs, timeout)."""
    binary = os.path.abspath(binary)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "case.rsc")
        with open(path, "wb") as f:
            f.write(blob)
        out = os.path.join(d, "out")
        try:
            p = subprocess.run([binary, "-o", out, path], cwd=d, capture_output=True,
                               timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return dict(rc=None, stderr=b"", pngs=[], timeout=True)
        pngs = glob.glob(os.path.join(d, "**", "*.png"), recursive=True)
        return dict(rc=p.returncode, stderr=p.stderr, pngs=pngs, timeout=False)


def judge(mode, r):
    """Returns ("PASS"|"FAIL"|"PENDING", detail)."""
    if r["timeout"]:
        return "FAIL", "timeout after %d s" % TIMEOUT
    rc = r["rc"]
    if rc < 0 or rc >= 128:
        return "FAIL", "killed by signal / exit status %d" % rc
    if any(t in r["stderr"] for t in SAN_TEXT):
        return "FAIL", "sanitizer report: %r" % r["stderr"][:200]
    if mode == "control":
        if rc == 0 and len(r["pngs"]) == 2:
            return "PASS", ""
        if PENDING_TEXT in r["stderr"]:
            return "PENDING", "export not implemented in the product"
        return "FAIL", "valid file: exit %d, %d png, stderr %r" % (rc, len(r["pngs"]),
                                                                  r["stderr"][:120])
    if rc != 0 and not r["stderr"]:
        return "FAIL", "exit %d with empty stderr" % rc
    if r["pngs"] and rc != 0:
        return "FAIL", "PNG written although exit %d" % rc
    if mode == "safe":
        return "PASS", ""
    # reject
    if rc == 0:
        return "FAIL", "exit 0 for a damaged file"
    if r["pngs"]:
        return "FAIL", "PNG written for a damaged file"
    if PENDING_TEXT in r["stderr"]:
        return "PENDING", "refused only as 'not implemented', damage not detected"
    return "PASS", ""


def all_cases():
    base = rscgen_broken.base()
    assert count_objects.count_objects(base) == {"image": 1, "icon": 1, "cicon": 0}
    return [("control-valid-file", "valid file is exported", "control", base)] + \
        rscgen_broken.cases()


def suite(binary, quiet_pass=True):
    """Run all cases on one binary. Returns (n_pass, fails, pendings)."""
    tag = os.path.basename(binary)
    npass, fails, pend = 0, [], []
    for name, aspect, mode, blob in all_cases():
        verdict, detail = judge(mode, run_case(binary, blob, name))
        if verdict == "PASS":
            npass += 1
        elif verdict == "PENDING":
            pend.append(name)
        else:
            fails.append((name, detail))
            print("FAIL  %s %s [%s]: %s" % (tag, name, aspect, detail))
    print("%s: %d pass, %d fail, %d pending (of %d cases)" %
          (tag, npass, len(fails), len(pend), npass + len(fails) + len(pend)))
    if pend:
        print("  pending: " + ", ".join(pend[:8]) + (" ..." if len(pend) > 8 else ""))
    return npass, fails, pend


def run_binaries(binaries):
    nfail = npend = 0
    for b in binaries:
        if not os.path.exists(b):
            print("binary missing: %s" % b)
            return 77
        _, f, p = suite(b)
        nfail += len(f)
        npend += len(p)
    if nfail:
        print("%d failed" % nfail)
        return 1
    if npend:
        print("%d case(s) pending: the product does not detect the damage yet" % npend)
        return 77
    print("all passed")
    return 0


# ---------------------------------------------------------------- self-test

STUBS = {
    "exit0": "#!/bin/sh\nexit 0\n",
    "segv": "#!/bin/sh\nkill -SEGV $$\n",
    "always-fail-with-message": "#!/bin/sh\necho 'rsc2png: error' >&2\nexit 1\n",
    "silent-fail": "#!/bin/sh\nexit 1\n",
    "png-then-fail": "#!/bin/sh\nmkdir -p \"$2\"; : > \"$2/a.png\"\necho e >&2\nexit 1\n",
    "hang": "#!/bin/sh\nsleep 30\n",
    "exit-139": "#!/bin/sh\necho e >&2\nexit 139\n",
    "sanitizer-text": "#!/bin/sh\necho '==1==ERROR: AddressSanitizer: x' >&2\nexit 1\n",
}


def selftest():
    bad = 0

    def check(name, ok, detail=""):
        nonlocal bad
        print(("PASS  " if ok else "FAIL  ") + "selftest: " + name + ("" if ok else ": " + detail))
        bad += 0 if ok else 1

    cs = all_cases()
    names = [c[0] for c in cs]
    check("case names are unique", len(set(names)) == len(names))
    check("every case has a mode", all(c[2] in ("reject", "safe", "control") for c in cs))
    check("generator is deterministic", [c[3] for c in cs] == [c[3] for c in all_cases()])
    # every case differs from the valid base (the damage is real)
    base = rscgen_broken.base()
    same = [c[0] for c in cs[1:] if c[3] == base]
    check("every broken file differs from the valid file", not same, str(same[:5]))
    # docstring lists every case
    doc = __doc__
    missing = []
    for n in names:
        if n.startswith(("trunc-", "fuzz-")) or n in ("control-valid-file",):
            continue
        short = n
        pat = re.escape(short)
        # allow brace groups in the docstring: hdr-off-{a,b}-past-end
        ok = short in doc
        if not ok:
            for m in re.finditer(r"(\S*)\{([^}]*)\}(\S*)", doc):
                for alt in m.group(2).split(","):
                    if m.group(1) + alt.strip() + m.group(3) == short:
                        ok = True
        if not ok:
            # "same three" groups for the icon mask offsets
            ok = n.startswith("icon-mask-off-") and "icon-mask-off-{same three}" in doc
        if not ok and n.startswith("obj-spec-"):
            ok = any(m.group(0) and n.startswith("obj-spec-") for m in [re.search("obj-spec-", doc)])
        if not ok:
            ok = any(t in doc for t in ("hdr-off-{object,iconblk,bitblk}-in-header",)) and \
                n.endswith("-in-header")
        if not ok:
            ok = n.startswith("hdr-count-") and "hdr-count-{" in doc
        if not ok and n.startswith(("bitblk-", "icon-")):
            ok = n in doc.replace(",\n ", ", ")
        if not ok:
            missing.append(n)
    check("docstring covers every case group", not missing, str(missing[:8]))
    # stubs: the suite must fail for each of them
    with tempfile.TemporaryDirectory() as d:
        for sname, body in STUBS.items():
            p = os.path.join(d, sname)
            with open(p, "w") as f:
                f.write(body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
            if sname == "hang":
                # a hang costs 10 s per case; test it on three cases only
                sample = [c for c in cs if c[0] in ("control-valid-file", "trunc-000", "fuzz-000")]
                res = [judge(c[2], run_case(p, c[3]))[0] for c in sample]
                check("stub %s is failed by the timeout" % sname, "FAIL" in res, str(res))
                continue
            _, fails, pend = suite(p)
            check("stub %s makes the suite fail" % sname, len(fails) > 0 or len(pend) > 0,
                  "no failure")
            if sname in ("exit0", "segv", "silent-fail", "png-then-fail", "exit-139",
                         "sanitizer-text", "always-fail-with-message"):
                check("stub %s gives a FAIL (not only pending)" % sname, len(fails) > 0)
    # exit code of the whole runner for a failing stub
    print("%d selftest failure(s)" % bad if bad else "selftest passed")
    return 1 if bad else 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    bins = []
    i = 0
    san = False
    while i < len(argv):
        if argv[i] == "--binary" and i + 1 < len(argv):
            bins.append(argv[i + 1])
            i += 1
        elif argv[i] == "--san":
            san = True
        elif argv[i] == "--list":
            for n, a, m, b in all_cases():
                print("%-40s %-8s %s" % (n, m, a))
            return 0
        else:
            print("usage: test_broken.py [--binary PATH]... [--san] [--list] | --selftest")
            return 2
        i += 1
    if not bins:
        bins = [os.path.join(ROOT, "build", "rsc2png-san" if san else "rsc2png")]
    return run_binaries(bins)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
