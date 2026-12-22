"""T-0010 tester driver (evidence, not a permanent test): --list-objects against generator files.
usage: python3 -I T-0010-driver.py BINARY SCRATCHDIR
Expected listing is computed from the generator layout (rscgen_cicon.entry_off, mono_len), not by the product."""
import os, re, subprocess, sys
sys.path.insert(0, "/home/ragnar/git_repos/rsc2png/tests")
import rscgen_cicon as g

BIN = sys.argv[1]
WD = sys.argv[2]
os.makedirs(WD, exist_ok=True)
res = []


def run(blob, name="t"):
    p = os.path.join(WD, name + ".rsc")
    open(p, "wb").write(blob)
    try:
        r = subprocess.run([BIN, "--list-objects", p], capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        return None, "", "TIMEOUT"
    return r.returncode, r.stdout.decode(), r.stderr.decode()


def san_bad(err, rc):
    return rc is None or rc < 0 or rc > 127 or "Sanitizer" in err or "runtime error" in err


def parse(out):
    objs = []
    cur = None
    for ln in out.splitlines():
        m = re.match(r"  cicon (\d+)x(\d+) entries (\d+)$", ln)
        if m:
            cur = (int(m[1]), int(m[2]), int(m[3]), [])
            objs.append(cur)
            continue
        m = re.match(r"  entry (\d+) planes (\d+) (ok|defect) data (\d+)\+(\d+) mask (\d+)\+(\d+) "
                     r"(sel none|sel data (\d+)\+(\d+) mask (\d+)\+(\d+))$", ln)
        if m:
            sel = None if m[8] == "sel none" else tuple(int(m[i]) for i in (9, 10, 11, 12))
            cur[3].append((int(m[2]), m[3] == "ok", int(m[4]), int(m[5]), int(m[6]), int(m[7]), sel))
    return objs


def expect(cf):
    exp = []
    ci = 0
    for o in cf.objs:
        if o[0] != "cicon":
            continue
        c = o[1]
        m = g.mono_len(c.w, c.h)
        ents = []
        for k, e in enumerate(c.entries[:c.count]):
            off = cf.entry_off[ci][k]
            do = off + 22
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


fails = []


def ok(name, cond, info=""):
    res.append((name, cond))
    if not cond:
        fails.append(name)
    print(("PASS " if cond else "FAIL ") + name + " " + info)


def check_valid(name, cf):
    rc, out, err = run(cf.blob, name)
    good = (not san_bad(err, rc)) and rc == 0 and parse(out) == expect(cf) and err.strip() == ""
    ok(name, good, "rc=%s n=%s %s" % (rc, [o[2] for o in parse(out)], err.strip()[:100]))
    return rc, out, err


def pix_mask(n, w, h):
    p = g.default_pix(n, w, h)
    return p, g.make_mask(p, n)


for n in range(1, 9):
    for sel in ("distinct", "samemask", None):
        check_valid("valid-%dp-%s" % (n, sel), g.single(n, sel))
for w in (1, 8, 15, 16, 17, 31, 32, 33, 100):
    p, m = pix_mask(2, w, 4)
    check_valid("valid-w%d" % w, g.build([("cicon", g.CIcon(w, 4, [g.Entry(2, p, m)]))]))
cf = g.chain_148()
rc, out, err = check_valid("chain-1-4-8", cf)
ob = parse(out)
ok("chain-1-4-8-depths", [e[0] for e in ob[0][3]] == [1, 4, 8] and ob[0][2] == 3)
cf = g.build([("cicon", g.chain([(1, "distinct"), (2, None), (4, "samemask"), (8, "distinct")])),
              ("icon",) + g.mono_icon(1)[1:], ("cicon", g.chain([(3, None), (5, "samemask")]))])
rc, out, err = check_valid("chain-mixed", cf)
print(out)
ok("chain-mixed-sel-flags", [e[6] is not None for e in parse(out)[0][3]] == [True, False, True, True]
   and parse(out)[0][3][2][6][2] == parse(out)[0][3][2][4])
p, m = pix_mask(1, 2048, 1)
check_valid("size-2048x1", g.build([("cicon", g.CIcon(2048, 1, [g.Entry(1, p, m)]))]))
p, m = pix_mask(1, 16, 2048)
check_valid("size-16x2048", g.build([("cicon", g.CIcon(16, 2048, [g.Entry(1, p, m)]))]))

for p in (0, 9, 10, 11, 12, 13, 14, 15, 16, 24, 32):
    cf = g.build([("cicon", g.CIcon(16, 4, [g.Entry(p, None, None)]))])
    rc, out, err = run(cf.blob, "d")
    good = (rc not in (None, 0) and 1 <= rc <= 127 and not san_bad(err, rc) and parse(out) == expect(cf)
            and "object 1" in err and "entry 1" in err)
    ok("defect-alone-%d" % p, good, "rc=%s err=%s" % (rc, err.strip()[:90]))
    cf = g.build([("cicon", g.CIcon(16, 16, [g.entry_n(4, 16, "distinct", 16),
                                             g.Entry(p, None, None, sel_pix=True if p else None),
                                             g.entry_n(8, 16, None, 16)]))])
    rc, out, err = run(cf.blob, "d")
    o = parse(out)
    good = (rc not in (None, 0) and 1 <= rc <= 127 and not san_bad(err, rc) and o == expect(cf)
            and len(o[0][3]) == 3 and "entry 2" in err and "object 1" in err
            and o[0][3][0][1] and o[0][3][2][1] and not o[0][3][1][1])
    ok("defect-chain-%d" % p, good, "rc=%s err=%s" % (rc, err.strip()[:90]))

# entry size outside the file
for p in (9, 16, 32):
    cf = g.build([("cicon", g.CIcon(16, 4, [g.Entry(p, None, None, cut=5)])), ("cicon", g.chain([(2, None)]))])
    rc, out, err = run(cf.blob, "o")
    ok("cut-entry-%d" % p, rc not in (None, 0) and not san_bad(err, rc) and "object 1" in err,
       "rc=%s err=%s out=%r" % (rc, err.strip()[:120], out.strip()[-80:]))
p, m = pix_mask(1, 16, 4)
b = g.build([("cicon", g.CIcon(16, 4, [g.Entry(1, p, m)]))])
for pf in (65535, 40000, 32768):
    blob = g.patch(b.blob, b.entry_off[0][0], ">H", pf)
    rc, out, err = run(blob, "pf")
    ok("planes-field-%d-outside" % pf, rc not in (None, 0) and not san_bad(err, rc) and "skipped" in err,
       "rc=%s err=%s" % (rc, err.strip()[:120]))

base = g.build([("cicon", g.chain([(1, "distinct"), (2, "samemask")]))])
bad = []
silent = []
for cut in range(len(base.blob)):
    rc, out, err = run(base.blob[:cut], "tr")
    if san_bad(err, rc):
        bad.append((cut, rc, err[:100]))
    if cut >= base.rec_off[0] and (rc == 0 or err.strip() == ""):
        silent.append(cut)
ok("truncation-all-%d-positions-no-crash" % len(base.blob), not bad, str(bad[:3]))
ok("truncation-in-record-nonzero-with-message", not silent, str(silent[:5]))

for n in (255, 256, 257, 300):
    p, m = pix_mask(1, 16, 1)
    cf = g.build([("cicon", g.CIcon(16, 1, [g.Entry(1, p, m) for _ in range(n)]))])
    rc, out, err = run(cf.blob, "cap")
    o = parse(out)
    print("count %d: rc=%s listed=%s err=%s" % (n, rc, [x[2] for x in o], err.strip()[:100]))
    ok("cap-%d" % n, not san_bad(err, rc) and ((o == expect(cf) and rc == 0) if n <= 256
                                              else (rc not in (None, 0) and err.strip() != "")))


def tf(name, blob):
    rc, out, err = run(blob.blob if hasattr(blob, "blob") else blob, name)
    ok(name, rc not in (None, 0) and 1 <= rc <= 127 and not san_bad(err, rc) and "object 1" in err
       and "skipped" in err, "rc=%s err=%s" % (rc, err.strip()[:110]))


def mk(**kw):
    return g.build([("cicon", g.chain([(2, "distinct")])), ("cicon", g.chain([(3, None)]))], **kw)


for v in (0x7FFFFFFF, 0xFFFFFFF0, 0, 0xFFFFFFFF):
    tf("table-off-%x" % v, mk(ext_table_off=v))
c = mk()
tf("table-off-past-end", mk(ext_table_off=len(c.blob) + 100))
tf("table-off-eof", mk(ext_table_off=len(c.blob)))
for v in (len(c.blob) + 1000, 0, 0xFFFF):
    tf("rssize-%x" % v, mk(rssize=v))
tf("table-unterminated", mk(table_end=0))
tf("vrsn-no-ext", g.patch(c.blob, 0, ">H", 0))
for sp in (1, 2, 5, 0x7FFFFFFF, 0xFFFFFFFF):
    tf("spec-%x" % sp, g.build([("cicon", g.CIcon(16, 4, [g.entry_n(1, 16, None, 4)], spec=sp))]))
cfx = g.single(1)
for (w, h) in ((0, 4), (16, 0), (2049, 4), (16, 2049), (65535, 65535), (32768, 32768), (65535, 16), (0, 0)):
    blob = g.patch(cfx.blob, cfx.rec_off[0] + 22, ">H", w)
    blob = g.patch(blob, cfx.rec_off[0] + 24, ">H", h)
    tf("size-%dx%d" % (w, h), blob)
for cnt in (0xFFFFFFFF, 0x7FFFFFFF, 0x10000, 2, 1000):
    blob = g.patch(cfx.blob, cfx.rec_off[0] + 34, ">I", cnt)
    rc, out, err = run(blob, "cnt")
    ok("count-%x" % cnt, rc not in (None, 0) and not san_bad(err, rc) and "object 1" in err,
       "rc=%s err=%s" % (rc, err.strip()[:100]))
blob = g.patch(cfx.blob, cfx.rec_off[0] + 34, ">I", 0)
rc, out, err = run(blob, "cnt0")
ok("count-0-safe", not san_bad(err, rc) and parse(out)[0][2] == 0, "rc=%s" % rc)


def cyc(cnt, mode):
    p, m = pix_mask(1, 16, 4)
    p2, m2 = pix_mask(2, 16, 4)
    e1 = g.Entry(1, p, m)
    e2 = g.Entry(2, p2, m2)
    if mode == "self":
        e1.next_res = lambda offs, i: offs[0]
        es = [e1]
    else:
        e1.next_res = lambda offs, i: offs[1]
        e2.next_res = lambda offs, i: offs[0]
        es = [e1, e2]
    return g.build([("cicon", g.CIcon(16, 4, es, count=cnt))])


for mode, good_cnt, bad_cnt in (("self", 1, 2), ("two", 2, 3)):
    cf = cyc(good_cnt, mode)
    rc, out, err = run(cf.blob, "cy")
    ok("cycle-%s-consistent" % mode, rc == 0 and not san_bad(err, rc) and parse(out) == expect(cf), "rc=%s" % rc)
    for cnt in (bad_cnt, 0x10000, 0xFFFFFFFF):
        cf = cyc(cnt, mode)
        rc, out, err = run(cf.blob, "cy")
        ok("cycle-%s-count-%x" % (mode, cnt), rc not in (None, 0) and not san_bad(err, rc) and "object 1" in err,
           "rc=%s err=%s" % (rc, err.strip()[:90]))

print("TOTAL", len(res), "FAILS", len(fails), fails)
