"""T-0030: embedded palette tables (src/palette.c) against docs/research/palettes-8plane-dump.txt,
structure rules, lookup contract, mutant proof. Uses only tracked files (no pal/*.pal, no rsrc/).
Exit 0 all passed, 1 a check failed. Output: one PASS/FAIL line per check."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DUMP = os.path.join(ROOT, "docs", "research", "palettes-8plane-dump.txt")
DRV = os.path.join(HERE, "palette_driver.c")
PALC = os.path.join(ROOT, "src", "palette.c")
FAILED = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else ": " + str(detail)[:600]))
    if not ok:
        FAILED.append(name)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def parse_dump(path):
    """Own parser. Returns {'gem': [...256 of (raw3, r255 3)], 'nvdi': [...]}."""
    pals, cur = {}, None
    line_re = re.compile(r"^(\d+) (\d+) (\d+) (\d+) \[(\d+), (\d+), (\d+)\]$")
    for ln in open(path, encoding="ascii").read().splitlines():
        if ln.startswith("pal/"):
            cur = os.path.basename(ln.split()[0])[:-4]
            pals[cur] = []
            continue
        m = line_re.match(ln)
        if not m or cur is None:
            raise ValueError("bad dump line: %r" % ln)
        v = [int(x) for x in m.groups()]
        if v[0] != len(pals[cur]):
            raise ValueError("pen order broken at %r" % ln)
        pals[cur].append((tuple(v[1:4]), tuple(v[4:7])))
    return pals


def half_up(v):
    return (v * 255 * 2 + 1000) // 2000   # floor(v*255/1000 + 1/2), integer arithmetic


def build(tmp, tag, palc, flags):
    exe = os.path.join(tmp, "drv-" + tag)
    r = sh(["gcc", "-std=c99", "-Wall", "-Wextra", "-Wpedantic", "-Werror"] + flags +
           [DRV, palc, "-I", os.path.join(ROOT, "src"), "-o", exe])
    return exe, r


def dump_table(exe, pid):
    r = sh([exe, "dump", str(pid)])
    if r.returncode != 0:
        return None, r
    rows = [tuple(int(x) for x in ln.split()) for ln in r.stdout.splitlines()]
    return rows, r


def lookup(exe, pid, pen):
    r = sh([exe, "lookup", str(pid), str(pen)])
    m = re.match(r"rc=(-?\d+) rgb=(\d+),(\d+),(\d+)$", r.stdout.strip())
    if r.returncode != 0 or not m:
        return None, r
    return (int(m.group(1)), tuple(int(m.group(i)) for i in (2, 3, 4))), r


def content_checks(exe, pals, tag):
    """AC-1..AC-4 against one driver build. Returns nothing; records through check()."""
    tabs = {}
    for pid, name in ((0, "gem"), (1, "nvdi")):
        rows, r = dump_table(exe, pid)
        ok = rows is not None and len(rows) == 256 and [x[0] for x in rows] == list(range(256))
        check("%s driver dumps %s with 256 pens" % (tag, name), ok, r.stderr + r.stdout[:200])
        if not ok:
            return
        tabs[name] = [x[1:] for x in rows]
        d = pals[name]
        # AC-1: both comparisons, every value
        bad_col = [(p, c) for p in range(256) for c in range(3) if tabs[name][p][c] != d[p][1][c]]
        bad_rnd = [(p, c) for p in range(256) for c in range(3) if tabs[name][p][c] != half_up(d[p][0][c])]
        bad_agree = [(p, c) for p in range(256) for c in range(3) if d[p][1][c] != half_up(d[p][0][c])]
        check("AC1 %s %s: 768 values equal the [r255,g255,b255] column" % (tag, name), not bad_col, bad_col[:5])
        check("AC1 %s %s: 768 values equal round-half-up of raw*255/1000" % (tag, name), not bad_rnd, bad_rnd[:5])
        check("AC1 %s %s: dump column and recomputed rounding agree (oracle sane)" % (tag, name),
              not bad_agree, bad_agree[:5])
    # AC-2: ties in gem
    ties = [(p, c) for p in range(256) for c in range(3) if pals["gem"][p][0][c] == 500]
    check("AC2 %s: exactly 9 gem raw-500 values in the dump" % tag, len(ties) == 9, len(ties))
    check("AC2 %s: all 9 tie values are 128 in the table" % tag,
          all(tabs["gem"][p][c] == 128 for p, c in ties), [(p, c, tabs["gem"][p][c]) for p, c in ties])
    # AC-3: structure
    g, n = tabs["gem"], tabs["nvdi"]
    lv = [half_up(v) for v in (0, 200, 400, 600, 800, 1000)]
    bad = [p for r_ in range(6) for g_ in range(6) for b_ in range(6)
           for p in [16 + 36 * r_ + 6 * g_ + b_] if g[p] != (lv[r_], lv[g_], lv[b_])]
    check("AC3 %s: gem pens 16..231 are the 6x6x6 cube 16+36r+6g+b" % tag, not bad, bad[:5])
    ramp = g[240:256]
    check("AC3 %s: gem pens 240..255 are a grey ramp (r=g=b, 255 down to 0 in steps of 17)" % tag,
          all(x[0] == x[1] == x[2] for x in ramp) and [x[0] for x in ramp] == [255 - 17 * k for k in range(16)],
          ramp)
    bad = [p for p in range(16, 230) if p != 60 and n[p] != g[p + 1]]
    check("AC3 %s: nvdi[p] == gem[p+1] for p 16..229 except 60" % tag, not bad, bad[:5])
    check("AC3 %s: nvdi[60] differs from gem[61] (the exception is real)" % tag, n[60] != g[61])
    check("AC3 %s: nvdi pen 60 equals dump (0,0,192)" % tag,
          n[60] == pals["nvdi"][60][1] == (0, 0, 192), n[60])
    check("AC3 %s: nvdi pen 248 equals dump (51,51,153)" % tag,
          n[248] == pals["nvdi"][248][1] == (51, 51, 153), n[248])
    # AC-4: lookup contract
    sent = (0xA5, 0x5A, 0xC3)
    for pid, name in ((0, "gem"), (1, "nvdi")):
        for pen in (0, 255):
            res, r = lookup(exe, pid, pen)
            check("AC4 %s: %s pen %d succeeds with the table value" % (tag, name, pen),
                  res is not None and res[0] == 0 and res[1] == tabs[name][pen], (res, r.stderr))
    for pid in (0, 1):
        for pen in (256, 0xFFFFFFFF):
            res, r = lookup(exe, pid, pen)
            check("AC4 %s: pal %d pen %#x fails, rgb untouched" % (tag, pid, pen),
                  res is not None and res[0] != 0 and res[1] == sent, (res, r.stderr))
    for pid in (2, -1, 0x7FFFFFFF):
        for pen in (0, 255):
            res, r = lookup(exe, pid, pen)
            check("AC4 %s: pal id %#x pen %d fails, rgb untouched" % (tag, pid & 0xFFFFFFFF, pen),
                  res is not None and res[0] != 0 and res[1] == sent, (res, r.stderr))
    # ids 0 and 1 are valid (PAL_GEM, PAL_NVDI per src/palette.h); the ticket lists 0 and 1
    # among ids to refuse, which contradicts palette.h. Not tested as refused; see evidence.


def mutate(src, old, new):
    assert src.count(old) == 1, "mutation anchor not unique: %r" % old
    return src.replace(old, new)


def mutants(tmp, pals):
    text = open(PALC, encoding="utf-8").read()
    gem0 = "static const unsigned char pal_gem[256][3] = {\n    {255, 255, 255}"
    nv60 = pals["nvdi"][60][1]
    nv248 = pals["nvdi"][248][1]
    gem61 = pals["gem"][61][1]
    gem249 = pals["gem"][249][1]
    fmt = lambda t: "{%d, %d, %d}" % t
    muts = []
    muts.append(("M1 one table value changed (gem pen 0 blue 255->254)",
                 mutate(text, gem0, gem0.replace("{255, 255, 255}", "{255, 255, 254}"))))
    # M2: pens 60/248 back to the shifted-gem values, located by pen position in the nvdi table
    start = text.index("pal_nvdi[256][3] = {")
    body_start = text.index("{", text.index("=", start)) + 1
    ents = list(re.finditer(r"\{(\d+), (\d+), (\d+)\}", text[body_start:]))
    def entry(p):
        m = ents[p]
        return body_start + m.start(), body_start + m.end(), m.group(0)
    s60, e60, t60 = entry(60)
    s248, e248, t248 = entry(248)
    assert t60 == fmt(nv60) and t248 == fmt(nv248), (t60, t248)
    m2 = text[:s60] + fmt(gem61) + text[e60:s248] + fmt(gem249) + text[e248:]
    muts.append(("M2 nvdi pens 60/248 set to the shifted-gem values gem[61]/gem[249]", m2))
    muts.append(("M2b nvdi pen 60 only set to gem[61]", text[:s60] + fmt(gem61) + text[e60:]))
    muts.append(("M3 pal id check changed (every non-gem id selects nvdi)",
                 mutate(text, "    if (id == PAL_NVDI)\n        return pal_nvdi;\n    return 0;",
                        "    return pal_nvdi;")))
    muts.append(("M3b pal id check changed (id 2 also accepted as gem)",
                 mutate(text, "    if (id == PAL_GEM)\n", "    if (id == PAL_GEM || (int)id == 2)\n")))
    muts.append(("M4 pen check changed (>= 256 to > 256)", mutate(text, "pen >= 256u", "pen > 256u")))
    for label, src in muts:
        d = tempfile.mkdtemp(dir=tmp)
        pc = os.path.join(d, "palette.c")
        open(pc, "w", encoding="utf-8").write(src)
        exe, r = build(d, "mut", pc, ["-O1"])
        check("mutant builds: " + label, r.returncode == 0, r.stderr)
        if r.returncode != 0:
            continue
        before = len(FAILED)
        saved_print = sys.stdout
        sys.stdout = open(os.devnull, "w")
        try:
            content_checks(exe, pals, "mutant")
        finally:
            sys.stdout.close()
            sys.stdout = saved_print
        caught = len(FAILED) > before
        newfails = FAILED[before:]
        del FAILED[before:]   # a caught mutant is the expected result, not a failure of the test
        check("mutant is detected: " + label, caught, "test still passed")
        if caught:
            print("      first failing check: " + newfails[0])


def main():
    pals = parse_dump(DUMP)
    check("dump parses: gem and nvdi, 256 pens each",
          sorted(pals) == ["gem", "nvdi"] and all(len(v) == 256 for v in pals.values()),
          {k: len(v) for k, v in pals.items()})
    if FAILED:
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        exes = {}
        for tag, flags in (("plain", ["-O1"]),
                           ("asan", ["-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-g"])):
            exe, r = build(tmp, tag, PALC, flags)
            check("build driver (%s, -std=c99 -Wall -Wextra -Wpedantic -Werror)" % tag, r.returncode == 0, r.stderr)
            exes[tag] = exe
        if FAILED:
            return 1
        for tag in ("plain", "asan"):
            content_checks(exes[tag], pals, tag)
        mutants(tmp, pals)
    print("%d check(s) failed" % len(FAILED) if FAILED else "all palette checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
