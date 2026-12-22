"""Stub model of the product for the colour icon tests (NOT the product, not to be shipped).

A small reference exporter in Python, written from docs/research/colour-icons.md and SPEC.md
section 5, used only by tests/test_cicon.py --selftest: it proves that the generator files,
the expected grids and the judging code agree with each other before the real exporter
exists (T-0010, T-0011), and, with the mutants below, that the tests catch wrong decoders.
It reads the file bytes with its own code: it shares only the palette tables (cicon_pal) and
the two provisional rules (cicon_map) with the generator. Run as the product:

  cicon_model.py [-o DIR] [-p|--pal gem|nvdi] file.rsc

Environment CICON_MODEL_MUTANT selects one deliberate bug (see MUTANTS).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cicon_map  # noqa: E402
import cicon_pal  # noqa: E402
import pngcmp  # noqa: E402

MUTANTS = ("plane-order", "plane-layout", "palette", "ignore-pal", "no-sel", "name", "pen-off",
           "sel-normal-mask", "sel-normal-data", "mask-inverted", "alpha-opaque", "over8-exported",
           "exit0", "silent", "first-entry-only", "mono-part", "index-off")
MUT = os.environ.get("CICON_MODEL_MUTANT", "")
CAP = 2048


class Defect(Exception):
    pass


def msg(text):
    if MUT != "silent":
        sys.stderr.write("rsc2png: " + text + "\n")


class Buf:
    def __init__(self, b):
        self.b = b

    def u(self, off, n):
        if off < 0 or off + n > len(self.b):
            raise Defect("read of %d bytes at %d outside the file (%d bytes)" % (n, off, len(self.b)))
        return int.from_bytes(self.b[off:off + n], "big")

    def need(self, off, n):
        if off < 0 or n < 0 or off + n > len(self.b):
            raise Defect("%d bytes at %d outside the file (%d bytes)" % (n, off, len(self.b)))


def bit(buf, off, x):
    return (buf.u(off + x // 8, 1) >> (7 - x % 8)) & 1


def pen_of(v, n):
    p = cicon_map.pen_for(v, n)
    return min(p + 1, 255) if MUT == "pen-off" else p


def decode(buf, d_off, m_off, planes, w, h, pal):
    wb = ((w + 15) // 16) * 2
    m = wb * h
    layout = cicon_map.PLANE_LAYOUT
    if MUT == "plane-layout":
        layout = "interleaved" if layout == "contiguous" else "contiguous"
    grid = []
    for y in range(h):
        row = []
        for x in range(w):
            mb = bit(buf, m_off + y * wb, x)
            if MUT == "mask-inverted":
                mb ^= 1
            if not mb:
                row.append((0, 0, 0, 0))
                continue
            v = 0
            for k in range(planes):
                o = d_off + (k * m + y * wb if layout == "contiguous" else (y * planes + k) * wb)
                sh = planes - 1 - k if MUT == "plane-order" else k
                v |= bit(buf, o, x) << sh
            r = cicon_pal.rgb(pal, pen_of(v, planes))
            row.append(r + (255,))
        grid.append(row)
    if MUT == "alpha-opaque":
        grid = [[(c[0], c[1], c[2], 255) for c in row] for row in grid]
    return grid


def walk_table(buf):
    """Returns (records, err): records[k] = dict(w, h, entries, err) or None if unreachable."""
    hd = [buf.u(2 * i, 2) for i in range(18)]
    if not hd[0] & 4:
        raise Defect("no extension array (vrsn %d)" % hd[0])
    ext = hd[17]
    toff = buf.u(ext + 4, 4)
    if toff in (0, 0xFFFFFFFF):
        raise Defect("no colour icon table")
    n, p = 0, toff
    while buf.u(p, 4) != 0xFFFFFFFF:
        n += 1
        p += 4
    pos = p + 4
    recs, dead = [], None
    for k in range(n):
        if dead:
            recs.append({"err": "record %d unreachable: %s" % (k, dead)})
            continue
        try:
            rec = {"err": None, "entries": []}
            w, h = buf.u(pos + 22, 2), buf.u(pos + 24, 2)
            count = buf.u(pos + 34, 4)
            m = ((w + 15) // 16) * 2 * h
            buf.need(pos, 38 + 2 * m + 12)
            rec["w"], rec["h"], rec["mono"] = w, h, (pos + 38, pos + 38 + m)   # data, mask
            q = pos + 38 + 2 * m + 12
            for j in range(count):
                pl = buf.u(q, 2)
                sel = buf.u(q + 10, 4) != 0
                size = 22 + pl * m + m + ((pl * m + m) if sel else 0)
                buf.need(q, size)
                rec["entries"].append(dict(planes=pl, sel=sel, off=q + 22, m=m))
                q += size
            pos = q
            if not (1 <= w <= CAP and 1 <= h <= CAP):
                rec["err"] = "icon size %dx%d outside 1..%d" % (w, h, CAP)
            recs.append(rec)
        except Defect as e:
            dead = str(e)
            recs.append({"err": "chain of record %d unusable: %s" % (k, dead)})
    return recs


def main(argv):
    out, pal, path = ".", "gem", None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-o" and i + 1 < len(argv):
            out = argv[i + 1]
            i += 1
        elif a in ("-p", "--pal") and i + 1 < len(argv):
            pal = argv[i + 1]
            i += 1
        else:
            path = a
        i += 1
    if path is None or pal not in ("gem", "nvdi"):
        sys.stderr.write("usage: cicon_model.py [-o DIR] [-p gem|nvdi] file.rsc\n")
        return 2
    if MUT == "ignore-pal":
        pal = "gem"
    if MUT == "palette":
        pal = "nvdi" if pal == "gem" else "gem"
    stem = os.path.splitext(os.path.basename(path))[0]
    buf = Buf(open(path, "rb").read())
    try:
        hd = [buf.u(2 * i, 2) for i in range(18)]
        obj_off, nobs = hd[1], hd[10]
        buf.need(obj_off, nobs * 24)
    except Defect as e:
        msg("file rejected: " + str(e))
        return 1
    os.makedirs(out, exist_ok=True)
    written, defects = [0], [0]

    def put(idx, suffix, grid):
        if MUT == "index-off":
            idx += 1
        pngcmp.write_png(os.path.join(out, "%s_%d_%s.png" % (stem, idx, suffix)), grid)
        written[0] += 1

    def defect(text):
        msg(text)
        defects[0] += 1

    table, terr = None, None
    for idx in range(nobs):
        typ = buf.u(obj_off + idx * 24 + 6, 2) & 0xFF
        spec = buf.u(obj_off + idx * 24 + 12, 4)
        if typ == 31:
            try:
                w, h = buf.u(spec + 22, 2), buf.u(spec + 24, 2)
                if not (1 <= w <= CAP and 1 <= h <= CAP):
                    raise Defect("icon size %dx%d" % (w, h))
                pm, pd = buf.u(spec, 4), buf.u(spec + 4, 4)
                wb = ((w + 15) // 16) * 2
                buf.need(pm, wb * h)
                buf.need(pd, wb * h)
                grid = [[((0, 0, 0, 255) if bit(buf, pd + y * wb, x) else (255, 255, 255, 255))
                         if bit(buf, pm + y * wb, x) else (0, 0, 0, 0) for x in range(w)]
                        for y in range(h)]
                put(idx, "icon", grid)
            except Defect as e:
                defect("object %d: %s" % (idx, e))
        elif typ == 33:
            if table is None and terr is None:
                try:
                    table = walk_table(buf)
                except Defect as e:
                    terr = str(e)
            if terr:
                defect("object %d: colour icon table unusable: %s" % (idx, terr))
                continue
            if spec >= len(table):
                defect("object %d: colour icon index %d outside the table of %d" % (idx, spec, len(table)))
                continue
            rec = table[spec]
            if rec["err"]:
                defect("object %d: %s" % (idx, rec["err"]))
                continue
            w, h = rec["w"], rec["h"]
            for j, e in enumerate(rec["entries"]):
                if MUT == "first-entry-only" and j:
                    break
                pl, m = e["planes"], e["m"]
                if (pl < 1 or pl > 8) and MUT != "over8-exported":
                    defect("colour icon object %d: entry %d has %d planes (1 to 8 are supported), "
                           "entry skipped" % (idx, j + 1, pl))
                    continue
                if MUT == "over8-exported" and pl > 8:
                    pl = 8
                d = e["off"]
                mask_off = d + pl * m if MUT != "over8-exported" else d + e["planes"] * m
                if MUT == "mono-part":
                    d, mask_off = rec["mono"]
                    pl = 1
                name = "cicon_%dbit" % pl if MUT != "name" else "cicon_%d" % pl
                put(idx, name, decode(buf, d, mask_off, pl, w, h, pal))
                if e["sel"] and MUT != "no-sel":
                    sd = mask_off + m
                    sm = sd + pl * m
                    if MUT == "sel-normal-mask":
                        sm = mask_off
                    if MUT == "sel-normal-data":
                        sd = d
                    # the selected mask is the normal mask if the header's sel_mask long is 0
                    if buf.u(d - 22 + 14, 4) == 0 and MUT != "sel-normal-mask":
                        sm = mask_off
                    put(idx, name + "_sel", decode(buf, sd, sm, pl, w, h, pal))
    if defects[0] and MUT == "exit0":
        return 0
    if not written[0] and not defects[0]:
        msg("nothing to export")
    return 1 if defects[0] or not written[0] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
