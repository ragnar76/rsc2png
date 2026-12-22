"""T-0004 checks: reader and RSHDR/object-table validation (uses the hidden option --list-objects).

Object counts come from tests/count_objects.py (independent oracle).
Run: python3 -I tests/test_reader.py   (exit 1 on any FAIL, rsrc missing -> SKIPPED lines)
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
import count_objects  # noqa: E402
import rscgen  # noqa: E402

RSRC_SKIPPED = []
BINS = [os.path.join(ROOT, "build", b) for b in ("rsc2png", "rsc2png-san")]
FAILED = []


def check(name, ok, detail=""):
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else " (%s)" % detail))
    if not ok:
        FAILED.append(name)


def run(b, path, cwd, env_list=True):
    env = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    args = ["--list-objects"] if env_list else []
    try:
        return subprocess.run([b] + args + ["-o", os.path.join(cwd, "o"), path], cwd=cwd, env=env,
                              capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        return None


def clean_fail(r):
    return (r is not None and r.returncode == 1 and bool(r.stderr)
            and b"Sanitizer" not in r.stderr and b"runtime error" not in r.stderr
            and not r.stderr.startswith(b"=="))


def listed(r):
    lines = r.stdout.decode().split("\n")
    return int(lines[0].split(":")[1])


def hdr_patch(blob, idx, val):
    b = bytearray(blob)
    struct.pack_into(">H", b, 2 * idx, val)
    return bytes(b)


def main():
    blob, _ = rscgen.mono_icon_rsc(rscgen.checker(16, 4), rscgen.full(16, 4))
    with tempfile.TemporaryDirectory() as d:
        def w(name, data):
            p = os.path.join(d, name)
            open(p, "wb").write(data)
            return p

        for b in BINS:
            tag = os.path.basename(b)
            if not os.path.exists(b):
                print("SKIPPED  %s missing" % tag)
                FAILED.append(tag + " missing")
                continue
            # AC-5: synthetic valid file, count 1
            r = run(b, w("ok.rsc", blob), d)
            check("AC-5 %s: synthetic icon accepted, objects == expected (1)" % tag,
                  r is not None and r.returncode == 0 and listed(r) == 1
                  and count_objects.total(count_objects.count_objects(blob)) == 1,
                  "" if r is None else r.stderr.decode())
            # AC-3: zero exportable objects: nobs=0 ; and only non-image object
            for name, data in (("nobs0", hdr_patch(blob, 10, 0)),
                               ("hdronly", blob[:36]),
                               ("rootonly", hdr_patch(blob, 10, 1))):
                r = run(b, w(name + ".rsc", data), d)
                check("AC-3 %s: %s -> message, non-zero exit" % (tag, name),
                      clean_fail(r), "" if r is None else "exit %d %r" % (r.returncode, r.stderr))
            # AC-4: truncation at every length, empty, counts bigger than file
            bad = []
            for n in range(0, len(blob)):
                r = run(b, w("t.rsc", blob[:n]), d)
                if n < 36 or n < len(blob):
                    # truncations may legitimately still parse if all tables fit; require no crash
                    if r is None or r.returncode not in (0, 1) or b"runtime error" in r.stderr \
                            or b"Sanitizer" in r.stderr:
                        bad.append(n)
            check("AC-4 %s: every truncation 0..%d bytes: no crash/hang/sanitizer report" % (tag, len(blob) - 1),
                  not bad, str(bad[:10]))
            short = [n for n in (0, 1, 10, 35)]
            check("AC-4 %s: <36 byte files exit 1 with message" % tag,
                  all(clean_fail(run(b, w("s.rsc", blob[:n]), d)) for n in short))
            # AC-1: each field, set beyond file -> message naming the field
            fields = [(1, "rsh_object", 0xFFF0), (2, "rsh_tedinfo", 0xFFF0), (3, "rsh_iconblk", 0xFFF0),
                      (4, "rsh_bitblk", 0xFFF0), (5, "rsh_frstr", 0xFFF0), (6, "rsh_string", 0xFFF0),
                      (7, "rsh_imdata", 0xFFF0), (8, "rsh_frimg", 0xFFF0), (9, "rsh_trindex", 0xFFF0)]
            for idx, fname, v in fields:
                p = hdr_patch(blob, idx, v)
                # tedinfo/bitblk/frimg only checked if count != 0: give them a count
                cnt = {2: 12, 4: 14, 8: 16}.get(idx)
                if cnt:
                    p = hdr_patch(p, cnt, 1)
                r = run(b, w("f.rsc", p), d)
                check("AC-1 %s: %s out of range -> names field, exit 1" % (tag, fname),
                      clean_fail(r) and fname.encode() in r.stderr,
                      "" if r is None else r.stderr.decode().strip())
            for idx, fname in ((10, "rsh_nobs"), (11, "rsh_ntree"), (12, "rsh_nted"),
                               (13, "rsh_nib"), (14, "rsh_nbb"), (16, "rsh_nimages")):
                p = hdr_patch(blob, idx, 0xFFFF)
                if idx == 12:
                    p = hdr_patch(p, 2, 40)
                if idx == 14:
                    p = hdr_patch(p, 4, 40)
                if idx == 16:
                    p = hdr_patch(p, 8, 40)
                r = run(b, w("f.rsc", p), d)
                check("AC-1 %s: count %s = 65535 -> names field, exit 1" % (tag, fname),
                      clean_fail(r) and fname.encode() in r.stderr,
                      "" if r is None else r.stderr.decode().strip())
            # table offset near 0xFFFF with a real count: overflow-prone sums
            p = hdr_patch(hdr_patch(blob, 1, 0xFFFF), 10, 0xFFFF)
            check("AC-1 %s: offset 0xFFFF + nobs 0xFFFF no overflow" % tag, clean_fail(run(b, w("f.rsc", p), d)))
            # ob_spec outside the file
            ob = bytearray(blob)
            struct.pack_into(">I", ob, 36 + 24 + 12, 0xFFFFFFF0)
            r = run(b, w("f.rsc", bytes(ob)), d)
            check("AC-1 %s: ob_spec far outside -> message, exit 1" % tag, clean_fail(r))
            struct.pack_into(">I", ob, 36 + 24 + 12, len(blob) - 10)
            r = run(b, w("f.rsc", bytes(ob)), d)
            check("AC-1 %s: ob_spec struct straddling EOF -> message, exit 1" % tag, clean_fail(r))
            # odd offsets (unaligned) must be fine
            ob = bytearray(b"\0" + blob)
            r = run(b, w("odd.rsc", blob), d)
            # large file bound
            # all-0xFF and random garbage
            r = run(b, w("ff.rsc", b"\xff" * 4096), d)
            check("AC-4 %s: all-0xFF file -> clean error" % tag, clean_fail(r))
            import random
            rnd = random.Random(4)
            badr = 0
            for i in range(300):
                g = bytearray(blob)
                for _ in range(rnd.randint(1, 6)):
                    g[rnd.randrange(len(g))] = rnd.randrange(256)
                r = run(b, w("g.rsc", bytes(g)), d)
                if r is None or r.returncode not in (0, 1) or b"runtime error" in r.stderr \
                        or b"Sanitizer" in r.stderr:
                    badr += 1
            check("AC-4 %s: 300 random byte mutations: no crash/hang/sanitizer report" % tag, badr == 0, str(badr))

        # AC-5 on rsrc
        files = sorted(glob.glob(os.path.join(ROOT, "rsrc", "**", "*"), recursive=True))
        files = [f for f in files if f.lower().endswith(".rsc")]
        if not files:
            print("SKIPPED  AC-5 rsrc/ missing")
            RSRC_SKIPPED.append(1)
        for f in files:
            data = open(f, "rb").read()
            try:
                exp = count_objects.total(count_objects.count_objects(data))
            except ValueError as e:
                exp = None
            for b in BINS:
                if not os.path.exists(b):
                    continue
                r = run(b, f, d)
                rel = os.path.relpath(f, ROOT)
                if exp is None:
                    check("AC-5 %s %s: oracle rejects, product must reject" % (os.path.basename(b), rel),
                          clean_fail(r))
                elif exp == 0:
                    check("AC-3 %s %s: 0 objects -> non-zero exit" % (os.path.basename(b), rel), clean_fail(r))
                else:
                    ok = r is not None and r.returncode == 0 and listed(r) == exp
                    check("AC-5 %s %s: count == oracle (%d)" % (os.path.basename(b), rel, exp), ok,
                          "" if r is None else "exit %d out %r err %r" % (r.returncode, r.stdout[:20], r.stderr[:100]))
    if FAILED:
        print("%d failed" % len(FAILED))
        return 1
    if RSRC_SKIPPED:
        print("rsrc/ missing: other checks passed, AC-5 on real files not run")
        return 77
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
