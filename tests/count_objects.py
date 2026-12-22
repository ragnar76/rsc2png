"""Independent oracle for AC-1: the expected number of PNG files of an .rsc file.

Written without any code of the product (no call of rsc2png, no --list-objects, no import
of product code, nothing from ref/ or legacy/). It reads the bytes of the file itself.
Layout: docs/research/core-format.md and docs/research/colour-icons.md.

  header   18 big-endian words; word order vrsn, object, tedinfo, iconblk, bitblk, frstr,
           string, imdata, frimg, trindex, nobs, ntree, nted, nib, nbb, nstring, nimages,
           rssize (nstring BEFORE nimages)
  OBJECT   24 bytes: type word at +6 (low byte), ob_spec long at +12
  G_ICON   ob_spec = file offset of an ICONBLK (34 bytes: pmask, pdata, ptext longs, ...,
           wicon at +22, hicon at +24); G_IMAGE ob_spec = offset of a BITBLK (14 bytes:
           pdata long, bi_wb bytes at +4, bi_hl at +6)
  free images  table at rsh_frimg of rsh_nimages long offsets of BITBLKs
  G_CICON  ob_spec = INDEX into the colour icon table; the extension array sits at
           rsh_rssize (vrsn bit 2): [1] = offset of the table (N longs, ended by -1); the
           CICONBLK records follow the -1, variable size, found by walking. A record is the
           34-byte ICONBLK, a long entry count, mono data, mono mask, 12 text bytes, then
           `count` entries: 22-byte header (planes word, col_data, col_mask, sel_data,
           sel_mask, next_res longs), planes*M data, M mask, and if sel_data != 0 planes*M
           selected data and M selected mask; M = ((w+15)//16)*2*h bytes.
The chain is walked by COUNT, never by next_res, so no input can make it loop.

What counts as one PNG (SPEC.md sections 3 and 5): every G_ICON, every G_IMAGE (duplicate
BITBLK offsets of G_IMAGE objects are separate objects and each counts), every chain entry
with 1..8 planes, every such entry's selected image (sel_data != 0), every free image whose
BITBLK offset is not used by a G_IMAGE object and not earlier in the table. Not exported,
reported as 'unexportable': width or height 0 or above 2048, data outside the file, chain
entries with planes 0 or above 8 (neither normal nor _sel), free-table entries outside the
file or beyond FREEIMAGE_MAX. Faults that make the file or a whole colour icon unreadable
raise CountError (header or table outside the file, colour icon index or entry count
outside the data, count above CICON_MAX_ENTRIES). A 'duplicate-depth entry' (a second valid
entry with the same plane count in one chain, SPEC.md section 5, P-0013/P-0014) is skipped by the
product with a message: it is reported in 'dup_depth' and NOT counted, neither it nor its selected
image (A1 of T-0034). An invalid entry (planes 0 or above 8) does not reserve its plane count.

  count_objects.py [--table] [FILE|DIR]...   table of all .rsc files (default: rsrc/)
  count_objects.py --selftest                selftest on generated files
Exit codes: 0 ok, 1 error or selftest failure, 77 nothing to count.
"""
import os
import struct
import sys

G_IMAGE, G_ICON, G_CICON = 23, 31, 33
SIZE_CAP = 2048
CICON_MAX_ENTRIES = 256
FREEIMAGE_MAX = 4096
FIELDS = ("icons", "images", "cicon_entries", "sel_images", "free_images",
          "unexportable", "dup_depth", "total")


class CountError(ValueError):
    """The file cannot be counted: a clear message instead of a guess or a loop."""


def _u16(d, o):
    if o < 0 or o + 2 > len(d):
        raise CountError("read of 2 bytes at offset %d outside the file (%d bytes)" % (o, len(d)))
    return struct.unpack_from(">H", d, o)[0]


def _u32(d, o):
    if o < 0 or o + 4 > len(d):
        raise CountError("read of 4 bytes at offset %d outside the file (%d bytes)" % (o, len(d)))
    return struct.unpack_from(">I", d, o)[0]


def _mono_len(w, h):
    return ((w + 15) // 16) * 2 * h


def _dim_ok(w, h):
    return 1 <= w <= SIZE_CAP and 1 <= h <= SIZE_CAP


def _find_record(d, table_off, index):
    """Offset of the CICONBLK record with number `index`: walk the records before it."""
    p = table_off
    n = 0
    while True:  # table longs up to the -1; every step moves 4 bytes forward
        if _u32(d, p) == 0xFFFFFFFF:
            break
        p += 4
        n += 1
    p += 4  # records start behind the -1
    for _ in range(index + 1):
        if p + 38 > len(d):
            raise CountError("colour icon record %d lies outside the file" % index)
        start = p
        cnt = _u32(d, p + 34)
        w = _u16(d, p + 22)
        h = _u16(d, p + 24)
        if cnt > CICON_MAX_ENTRIES:
            raise CountError("colour icon record at %d: entry count %d above %d"
                             % (start, cnt, CICON_MAX_ENTRIES))
        m = _mono_len(w, h)
        p += 38 + 2 * m + 12
        for _e in range(cnt):
            if p + 22 > len(d):
                raise CountError("colour icon record at %d: entry count %d is larger than "
                                 "the data present" % (start, cnt))
            planes = _u16(d, p)
            sel = _u32(d, p + 10)
            p += 22 + planes * m + m + ((planes * m + m) if sel else 0)
            if p > len(d):
                raise CountError("colour icon record at %d: entry count %d is larger than "
                                 "the data present" % (start, cnt))
        if p > len(d):
            raise CountError("colour icon record at %d lies outside the file" % start)
        last = start
    return last


def _chain(d, rec):
    """(valid entries, selected images, unexportable entries, duplicate-depth entries) of
    the record at `rec`. Walks by the entry count only."""
    w, h = _u16(d, rec + 22), _u16(d, rec + 24)
    cnt = _u32(d, rec + 34)
    m = _mono_len(w, h)
    p = rec + 38 + 2 * m + 12
    valid = sel = unexp = dup = 0
    seen = set()
    for _ in range(cnt):
        if p + 22 > len(d):
            raise CountError("colour icon chain: entry count %d is larger than the data "
                             "present" % cnt)
        planes = _u16(d, p)
        has_sel = _u32(d, p + 10) != 0
        p += 22 + planes * m + m + ((planes * m + m) if has_sel else 0)
        if p > len(d):
            raise CountError("colour icon chain: entry count %d is larger than the data "
                             "present" % cnt)
        if 1 <= planes <= 8 and _dim_ok(w, h):
            if planes in seen:      # repeated plane count: entry and its _sel image skipped
                dup += 1
                continue
            seen.add(planes)
            valid += 1
            sel += 1 if has_sel else 0
        else:
            unexp += 1
    return valid, sel, unexp, dup


def count_objects(data):
    """Object counts {'image','icon','cicon'} of the object table (type bytes only; no colour
    icon record is read, so it never raises for a damaged chain). Used by the fault and
    fixture tests as a type counter; NOT the PNG count: see count_png()."""
    if len(data) < 36:
        raise ValueError("file shorter than the 36-byte header")
    h = struct.unpack(">18H", data[:36])
    obj_off, nobs = h[1], h[10]
    if obj_off + nobs * 24 > len(data):
        raise ValueError("object table lies outside the file")
    counts = {"image": 0, "icon": 0, "cicon": 0}
    for i in range(nobs):
        t = _u16(data, obj_off + i * 24 + 6) & 0xFF
        if t == G_IMAGE:
            counts["image"] += 1
        elif t == G_ICON:
            counts["icon"] += 1
        elif t == G_CICON:
            counts["cicon"] += 1
    return counts


def count_png(data):
    """Expected PNG count of an .rsc file (bytes). Keys: FIELDS plus 'cicon' (G_CICON objects)."""
    d = data
    if len(d) < 36:
        raise CountError("file shorter than the 36-byte header")
    h = struct.unpack(">18H", d[:36])
    vrsn, obj_off, nobs = h[0], h[1], h[10]
    frimg, nfree, rssize = h[8], h[16], h[17]
    if nobs and obj_off + nobs * 24 > len(d):
        raise CountError("object table lies outside the file")
    c = dict.fromkeys(FIELDS, 0)
    c["cicon"] = 0
    image_blks = set()
    table_off = None
    for i in range(nobs):
        o = obj_off + i * 24
        t = _u16(d, o + 6) & 0xFF
        spec = _u32(d, o + 12)
        if t == G_ICON:
            if spec + 34 > len(d):
                c["unexportable"] += 1
                continue
            w, hh = _u16(d, spec + 22), _u16(d, spec + 24)
            m = _mono_len(w, hh)
            pm, pd = _u32(d, spec), _u32(d, spec + 4)
            if _dim_ok(w, hh) and pm + m <= len(d) and pd + m <= len(d):
                c["icons"] += 1
            else:
                c["unexportable"] += 1
        elif t == G_IMAGE:
            image_blks.add(spec)
            if spec + 14 > len(d):
                c["unexportable"] += 1
                continue
            wb, hl, pd = _u16(d, spec + 4), _u16(d, spec + 6), _u32(d, spec)
            if _dim_ok(wb * 8, hl) and pd + wb * hl <= len(d):
                c["images"] += 1
            else:
                c["unexportable"] += 1
        elif t == G_CICON:
            c["cicon"] += 1
            if table_off is None:
                if not vrsn & 4:
                    raise CountError("G_CICON object %d but vrsn %d has no extension bit"
                                     % (i, vrsn))
                if rssize + 8 > len(d):
                    raise CountError("extension array at %d lies outside the file" % rssize)
                table_off = _u32(d, rssize + 4)
                if table_off in (0, 0xFFFFFFFF) or table_off >= len(d):
                    raise CountError("colour icon table offset %d invalid" % table_off)
            rec = _find_record(d, table_off, spec)
            v, s, u, du = _chain(d, rec)
            c["cicon_entries"] += v
            c["sel_images"] += s
            c["unexportable"] += u
            c["dup_depth"] += du
    if nfree:
        if frimg + 4 * nfree > len(d):
            raise CountError("free image table lies outside the file")
        seen = set(image_blks)
        for k in range(min(nfree, FREEIMAGE_MAX)):
            off = _u32(d, frimg + 4 * k)
            if off in seen:
                continue
            seen.add(off)
            if off + 14 > len(d):
                c["unexportable"] += 1
                continue
            wb, hl, pd = _u16(d, off + 4), _u16(d, off + 6), _u32(d, off)
            if _dim_ok(wb * 8, hl) and pd + wb * hl <= len(d):
                c["free_images"] += 1
            else:
                c["unexportable"] += 1
        c["unexportable"] += max(0, nfree - FREEIMAGE_MAX)
    c["total"] = (c["icons"] + c["images"] + c["cicon_entries"] + c["sel_images"]
                  + c["free_images"])
    return c


def total(counts):
    """Sum of a count_objects() result (object count) or the PNG total of count_png()."""
    return counts["total"] if "total" in counts else sum(counts.values())


# ---------------------------------------------------------------------------- table

def find_files(args):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    args = args or [os.path.join(root, "rsrc")]
    out = []
    for a in args:
        if os.path.isdir(a):
            for dp, _dn, fn in os.walk(a):
                out += [os.path.join(dp, f) for f in fn if f.lower().endswith(".rsc")]
        else:
            out.append(a)
    return sorted(out)


def table(files):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print("%-28s %6s %6s %8s %6s %6s %7s %7s %6s" % (
        "file", "icons", "images", "chainent", "sel", "free", "unexp", "dupdep", "TOTAL"))
    bad, grand, biggest = 0, 0, ("", 0)
    for f in files:
        name = os.path.relpath(f, root) if f.startswith(root) else f
        try:
            c = count_png(open(f, "rb").read())
        except CountError as e:
            print("%-28s ERROR %s" % (name, e))
            bad += 1
            continue
        print("%-28s %6d %6d %8d %6d %6d %7d %7d %6d" % (
            name, c["icons"], c["images"], c["cicon_entries"], c["sel_images"],
            c["free_images"], c["unexportable"], c["dup_depth"], c["total"]))
        grand += c["total"]
        if c["total"] > biggest[1]:
            biggest = (name, c["total"])
    print("files %d, errors %d, sum of totals %d, largest %s = %d"
          % (len(files), bad, grand, biggest[0], biggest[1]))
    return bad


# -------------------------------------------------------------------------- selftest

def _selftest_cases():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rscgen
    import rscgen_cicon as g
    import rscgen_objs as o

    def keyvals(c):
        return tuple(c[k] for k in ("icons", "images", "cicon_entries", "sel_images",
                                    "free_images", "unexportable", "dup_depth", "total"))

    cases = []  # (name, bytes, expected tuple or error substring)

    def add(name, blob, exp):
        cases.append((name, blob, exp))

    # (icons, images, chain, sel, free, unexp, dupdepth, total)
    blob, _ = rscgen.mono_icon_rsc(rscgen.checker(16, 8), rscgen.full(16, 8))
    add("T-0002 one icon", blob, (1, 0, 0, 0, 0, 0, 0, 1))
    add("T-0009 mixed_three", o.mixed_three()[0], (2, 1, 0, 0, 0, 0, 0, 3))
    add("T-0009 image only", o.odd_width_image()[0], (0, 1, 0, 0, 0, 0, 0, 1))
    add("T-0009 free image only", o.free_image_only()[0], (0, 0, 0, 0, 1, 0, 0, 1))
    add("T-0009 image + free image", o.mixed_with_free_image()[0], (0, 1, 0, 0, 1, 0, 0, 2))
    add("T-0009 object-less", o.object_less(), (0, 0, 0, 0, 0, 0, 0, 0))
    # free image table entry pointing to the BITBLK of a G_IMAGE object: exported once
    blob = o.mixed_with_free_image()[0]
    fr = struct.unpack(">18H", blob[:36])[8]
    obj = struct.unpack(">18H", blob[:36])[1]
    img_bb = struct.unpack(">I", blob[obj + 24 + 12: obj + 24 + 16])[0]
    add("free image = object BITBLK", g.patch(blob, fr, ">I", img_bb),
        (0, 1, 0, 0, 0, 0, 0, 1))
    # two free table entries with the same BITBLK offset: once
    r1 = rscgen.checker(16, 4)
    blob = o.build([], [(r1, 16), (r1, 16)])[0]
    fr = struct.unpack(">18H", blob[:36])[8]
    add("two free images, distinct BITBLK", blob, (0, 0, 0, 0, 2, 0, 0, 2))
    first = struct.unpack(">I", blob[fr:fr + 4])[0]
    add("two free table entries, same BITBLK offset",
        g.patch(blob, fr + 4, ">I", first), (0, 0, 0, 0, 1, 0, 0, 1))
    # chains
    add("chain 1,4,8 no sel", g.chain_148().blob, (0, 0, 3, 0, 0, 0, 0, 3))
    cm = g.build([("cicon", g.chain([(1, "distinct"), (4, None), (8, "samemask")])),
                  g.mono_icon(0)])
    add("mixed chain 1sel,4,8sel + mono icon", cm.blob, (1, 0, 3, 2, 0, 0, 0, 6))
    cm = g.build([("cicon", g.chain([(2, None), (3, "distinct")])),
                  ("cicon", g.chain([(1, "distinct"), (5, "distinct"), (7, None)])),
                  g.mono_icon(1), g.mono_icon(2)])
    add("two cicons, 5 entries, 3 sel, 2 icons", cm.blob, (2, 0, 5, 3, 0, 0, 0, 10))
    add("single 8 planes with sel", g.single(8).blob, (0, 0, 1, 1, 0, 0, 0, 2))
    # second chain entry with the same plane count: reported and subtracted (A1 of T-0034)
    cm = g.build([("cicon", g.chain([(4, "distinct"), (4, None), (8, None)]))])
    add("duplicate depth subtracted, reported", cm.blob, (0, 0, 2, 1, 0, 0, 1, 3))
    cm = g.build([("cicon", g.chain([(4, None), (4, "distinct")]))])
    add("duplicate depth with selected image: _sel subtracted too", cm.blob, (0, 0, 1, 0, 0, 0, 1, 1))
    cm = g.build([("cicon", g.chain([(8, "distinct"), (8, "distinct"), (8, "distinct")]))])
    add("same plane count three times: 2 duplicates", cm.blob, (0, 0, 1, 1, 0, 0, 2, 2))
    h4 = g.chain_height([4])
    cm = g.build([("cicon", g.CIcon(16, h4, [g.Entry(9), g.entry_n(4, 16, None, h4),
                                              g.entry_n(4, 16, None, h4)]))])
    add("9 planes then 4, 4: invalid does not reserve, second 4 is a duplicate", cm.blob,
        (0, 0, 1, 0, 0, 1, 1, 1))
    cm = g.build([("cicon", g.CIcon(16, h4, [g.Entry(17), g.entry_n(1, 16, None, h4)]))])
    add("17 planes then 1: 17 does not reserve plane count 1", cm.blob, (0, 0, 1, 0, 0, 1, 0, 1))
    cm = g.build([("cicon", g.chain([(4, None)])), ("cicon", g.chain([(4, None)]))])
    add("same plane count in two objects: no duplicate", cm.blob, (0, 0, 2, 0, 0, 0, 0, 2))
    # unexportable entries: planes 0 and 9; neither normal nor _sel counted
    h4 = g.chain_height([4])
    e9 = g.Entry(9, sel_pix=True)
    cm = g.build([("cicon", g.CIcon(16, h4, [g.entry_n(4, 16, "distinct", h4), e9,
                                              g.Entry(0), g.entry_n(2, 16, None, h4)]))])
    add("planes 9 and 0 entries not counted", cm.blob, (0, 0, 2, 1, 0, 2, 0, 3))
    # cyclic next_res: the chain is walked by count, next_res (pointing at itself) is ignored
    def cyc(offs, i):
        return offs[i]
    e = [g.Entry(1, g.default_pix(1), g.make_mask(g.default_pix(1), 1), next_res=cyc),
         g.Entry(1, g.default_pix(1), g.make_mask(g.default_pix(1), 1), next_res=cyc)]
    cm = g.build([("cicon", g.CIcon(16, 4, e))])
    add("cyclic next_res: terminates, counted by count (second entry is a duplicate)", cm.blob,
        (0, 0, 1, 0, 0, 0, 1, 1))
    # errors
    good = g.build([("cicon", g.chain([(1, None), (4, None)]))])
    gb = good.blob
    rec = good.rec_off[0]
    add("ERR count larger than data", g.patch(gb, rec + 34, ">I", 3), "larger than the data")
    add("ERR count huge", g.patch(gb, rec + 34, ">I", 0xFFFFFFFF), "above 256")
    add("ERR count 257", g.patch(gb, rec + 34, ">I", 257), "above 256")
    add("ERR colour icon index out of range", g.build(
        [("cicon", g.CIcon(16, 4, [g.entry_n(1, 16, None, 4)], spec=5))]).blob, "outside")
    add("ERR table offset outside file", g.patch(gb, good.ext_off + 4, ">I", len(gb) + 100),
        "invalid")
    add("ERR extension array outside file", g.patch(gb, 34, ">H", 0xFFF0), "outside")
    add("ERR table not ended by -1", g.patch(gb, good.table_off + 4, ">I", 0), "outside")
    add("ERR file shorter than header", gb[:20], "shorter")
    add("ERR object table outside file", gb[:60], "outside")
    return cases


def selftest():
    cases = _selftest_cases()
    bad = 0
    for name, blob, exp in cases:
        try:
            c = count_png(blob)
            got = tuple(c[k] for k in ("icons", "images", "cicon_entries", "sel_images",
                                       "free_images", "unexportable", "dup_depth", "total"))
            ok = isinstance(exp, tuple) and got == exp
            msg = "got %s want %s" % (got, exp)
        except CountError as e:
            ok = isinstance(exp, str) and exp in str(e)
            msg = "error '%s' want %r" % (e, exp)
        print("%s %s: %s" % ("ok  " if ok else "FAIL", name, msg))
        bad += not ok
    print("selftest: %d cases, %d failed" % (len(cases), bad))
    return 1 if bad else 0


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if "--selftest" in argv:
        return selftest()
    files = find_files(args)
    if not files:
        print("no .rsc files")
        return 77
    return 1 if table(files) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
