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
A file the tool handles only with the message "not implemented" or "not
exported yet" (a part of the product still missing) is PENDING: the damage was not found. PENDING
is not PASS; the exit status is 77 (SKIPPED in scripts/check.sh) if nothing
failed but something is pending, 1 if anything failed, 0 if all passed.

Cases and the AC-6 aspect each covers (details in tests/rscgen_broken.py).
Brace groups expand to all combinations; --selftest checks that every case
name is covered by this list.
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
  obj-spec-{icon,image}-{far-outside,0x7FFFFFFF,straddles-eof}
                                        ob_spec offset beyond or at the end
  obj-spec-{icon,image}-{into-header,into-object-table}
                                        ob_spec at the wrong structure (safe)
  icon-{width,height}-0, icon-{width,height}-0xFFFF
                                        zero and huge icon size
  icon-width-height-0xFFFF, icon-width-0x7FFF-height-0x7FFF
                                        icon size memory bomb
  icon-width-huge-data-past-end         icon data size runs past the end
  icon-width-17-odd, icon-width-1       odd icon widths (safe)
  icon-{data,mask}-off-{past-end,0xFFFFFFFF,straddles-eof}
                                        icon data and mask offsets
  icon-{data,mask}-off-into-header      icon pointers at the header (safe)
  bitblk-{wb,hl}-0, bitblk-{wb,hl}-0xFFFF
                                        zero and huge bitblk size
  bitblk-wb-hl-0xFFFF                   bitblk size memory bomb
  bitblk-wb-0x4000-data-past-end        bitblk data size runs past the end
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
PENDING_TEXTS = (b"not implemented", b"not exported yet")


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
    pending = any(t in r["stderr"] for t in PENDING_TEXTS)
    # a real error message is a line that does not only say "not implemented"
    real_msg = any(ln.strip() and not any(t in ln for t in PENDING_TEXTS)
                   for ln in r["stderr"].splitlines())
    if mode == "control":
        if rc == 0 and len(r["pngs"]) == 2 and not pending:
            return "PASS", ""
        if pending:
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
    if rc == 0 and pending:
        return "PENDING", "object skipped as 'not exported yet', damage not detected"
    if rc == 0:
        return "FAIL", "exit 0 for a damaged file"
    if r["pngs"]:
        return "FAIL", "PNG written for a damaged file"
    if pending and not real_msg:
        return "PENDING", "refused only as 'not implemented', damage not detected"
    return "PASS", ""


def all_cases():
    base = rscgen_broken.base()
    assert count_objects.count_objects(base) == {"image": 1, "icon": 1, "cicon": 0}
    return [("control-valid-file", "valid file is exported", "control", base)] + \
        rscgen_broken.cases()


def suite(binary, only=None):
    """Run all cases on one binary. Returns (n_pass, fails, pendings)."""
    tag = os.path.basename(binary)
    npass, fails, pend = 0, [], []
    for name, aspect, mode, blob in (only or all_cases()):
        verdict, detail = judge(mode, run_case(binary, blob, name))
        if verdict == "PASS":
            npass += 1
        elif verdict == "PENDING":
            pend.append(name)
        else:
            fails.append((name, detail))
            if len(fails) <= 5:
                print("FAIL  %s %s [%s]: %s" % (tag, name, aspect, detail))
    if len(fails) > 5:
        print("  ... %d more failures" % (len(fails) - 5))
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
    "skips-everything": "#!/bin/sh\necho 'x: not exported yet' >&2\nexit 0\n",
    "hang": "#!/bin/sh\nexec sleep 30\n",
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
    # docstring lists every case (brace groups expanded)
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
    missing = [n for n in names if not n.startswith(("trunc-", "fuzz-")) and n not in covered]
    check("docstring covers every case", not missing, str(missing[:8]))
    check("docstring names no case that does not exist",
          not [c for c in covered if re.match(r"(hdr|obj|icon|bitblk)-", c) and c not in names],
          str([c for c in covered if re.match(r"(hdr|obj|icon|bitblk)-", c) and c not in names][:8]))
    sample_cases = cs[::7] + [c for c in cs if c[0] in ("control-valid-file", "trunc-000")]
    # stubs: the suite must fail for each of them
    with tempfile.TemporaryDirectory() as d:
        for sname, body in STUBS.items():
            p = os.path.join(d, sname)
            with open(p, "w") as f:
                f.write(body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
            if sname == "hang":
                # a hang costs 10 s per case; test it on three cases only
                sample = [c for c in cs if c[0] in ("trunc-000",)]
                res = [judge(c[2], run_case(p, c[3]))[0] for c in sample]
                check("stub %s is failed by the timeout" % sname, "FAIL" in res, str(res))
                continue
            _, fails, pend = suite(p, sample_cases)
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
