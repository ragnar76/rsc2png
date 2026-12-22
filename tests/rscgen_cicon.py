"""Generator of synthetic extended .rsc files (vrsn 4) with G_CICON objects.

Independent of the product. Layout from docs/research/colour-icons.md (findings 2 to 4):

  header (36, vrsn = 4)  | objects (24 each, root G_BOX first) | ICONBLKs + bitmaps of the
  mono G_ICON objects, if any | trindex (4) | extension array at rsh_rssize:
  3 longs [file length, offset of the colour icon table, 0] | colour icon table: one long
  (0) per G_CICON, then -1 | CICONBLK records one after the other.
  CICONBLK record: 34-byte ICONBLK, long = number of CICON entries, mono data M bytes,
  mono mask M bytes, 12 text bytes, then `count` CICON entries.
  CICON entry: 22-byte header (u16 planes, 5 longs: col_data, col_mask, sel_data,
  sel_mask, next_res), planes*M data, M mask, and if sel_data != 0: planes*M selected
  data and M selected mask. M = ((w + 15) // 16) * 2 * h. A G_CICON's ob_spec is its index
  into the table. The chain is walked by the count; next_res is only a "more follows"
  marker (1) and 0 on the last entry; the fault cases write other values into it.
Pixel value to pen and the plane layout are the two provisional rules of cicon_map.py.

Every file keeps the stem "cic" (the product names PNGs cic_<object index>_<type>.png;
object 0 is the root box, children are 1, 2, ...). expected(pal) returns {file name:
RGBA grid} for ONE palette ("gem" or "nvdi") computed here from the pixel grids, never
by the product. A mask bit 1 is opaque (alpha 255 with the palette colour), 0 is alpha 0.

Entry kinds: pix grid (list of rows of pixel values, planes 1..8); entries with more
than 8 planes (planes >= 9) carry filler bytes and have no expected PNG.
"""
import struct

import cicon_map
import cicon_pal
import rscgen_objs as ob

G_BOX, G_ICON, G_CICON = 20, 31, 33
CLEAR = (0, 0, 0, 0)
STEM = "cic"


def words(w):
    return (w + 15) // 16


def mono_len(w, h):
    return words(w) * 2 * h


def pack_planar(pix, planes, w):
    """Pixel value grid -> planar bytes in the layout selected in cicon_map.PLANE_LAYOUT."""
    pl = [[[(v >> k) & 1 for v in row] for row in pix] for k in range(planes)]
    if cicon_map.PLANE_LAYOUT == "contiguous":
        return b"".join(ob.pack_rows(p, w) for p in pl)
    return b"".join(ob.pack_rows([p[y]], w) for y in range(len(pix)) for p in pl)


def colour_grid(pix, mask, planes, pal):
    return [[(cicon_pal.rgb(pal, cicon_map.pen_for(v, planes)) + (255,)) if m else CLEAR
             for v, m in zip(pr, mr)] for pr, mr in zip(pix, mask)]


# ---- default pixel patterns -------------------------------------------------

def default_pix(n, w=16, h=None):
    """Pixel values of an n-plane icon: every value 0..2^n-1 occurs (n >= 5: 16 wide rows
    step by 16), so every pen of the palette that n planes can reach is used."""
    h = h or max(4, (1 << n) // 16)
    step = 16 if n > 4 else 1
    return [[(x + y * step) % (1 << n) for x in range(w)] for y in range(h)]


def sel_pix_of(pix, n):
    """Distinct selected image: value -> 3*value + 5 (a bijection mod 2^n, never equal)."""
    return [[(3 * v + 5) % (1 << n) for v in row] for row in pix]


def make_mask(pix, n, kind="a", extra=None):
    """Partly set mask. Contested pixels (cicon_map.contested) are always masked out, also
    those of `extra` (a second pixel grid that is shown through the same mask)."""
    def hole(x, y):
        if kind == "a":
            return (x * 7 + y * 3) % 5 == 0
        return (x * 5 + y * 2) % 4 == 0
    return [[0 if hole(x, y) or cicon_map.contested(pix[y][x], n)
             or (extra is not None and cicon_map.contested(extra[y][x], n)) else 1
             for x in range(len(pix[0]))] for y in range(len(pix))]


def mono_default(w, h):
    data = [[1 if (x // 2 + y) % 2 else 0 for x in range(w)] for y in range(h)]
    mask = [[1 if (x + 2 * y) % 3 else 0 for x in range(w)] for y in range(h)]
    return data, mask


# ---- entries and icons --------------------------------------------------------

class Entry:
    """One CICON chain entry.

    planes     real plane count the data bytes are sized for
    pix, mask  grids (pix None only for entries with more than 8 planes: filler data)
    sel_pix    grid of the selected image, True for filler (>8 planes), None for none
    sel_mask   grid of a distinct selected mask; None: the file carries the normal mask
               bytes in the selected-mask slot and the header's sel_mask long is 0
    planes_field  value written into the header (default planes)
    next_res   None (1 unless last), an int, or a function (entry_offsets, index) -> int
    cut        keep only that many bytes of the body behind the 22-byte header
    """

    def __init__(self, planes, pix=None, mask=None, sel_pix=None, sel_mask=None,
                 planes_field=None, next_res=None, cut=None):
        self.planes, self.pix, self.mask = planes, pix, mask
        self.sel_pix, self.sel_mask = sel_pix, sel_mask
        self.planes_field = planes if planes_field is None else planes_field
        self.next_res, self.cut = next_res, cut

    @property
    def has_sel(self):
        return self.sel_pix is not None

    @property
    def valid(self):
        return 1 <= self.planes_field <= 8 and self.planes == self.planes_field

    def size(self, w, h):
        m = mono_len(w, h)
        s = 22 + self.planes * m + m
        if self.has_sel:
            s += self.planes * m + m
        if self.cut is not None:
            s = 22 + min(self.cut, s - 22)
        return s

    def to_bytes(self, w, h, offsets, index, last):
        m = mono_len(w, h)
        if self.pix is not None:
            data = pack_planar(self.pix, self.planes, w)
            mask = ob.pack_rows(self.mask, w)
        else:
            data = bytes((i * 37 + 11) & 0xFF for i in range(self.planes * m))
            mask = bytes((i * 91 + 5) & 0xFF for i in range(m))
        body = data + mask
        if self.has_sel:
            if self.pix is not None:
                sd = pack_planar(self.sel_pix, self.planes, w)
            else:
                sd = bytes((i * 53 + 3) & 0xFF for i in range(self.planes * m))
            sm = ob.pack_rows(self.sel_mask if self.sel_mask is not None else self.mask, w) \
                if self.pix is not None else bytes((i * 29 + 1) & 0xFF for i in range(m))
            body += sd + sm
        if self.cut is not None:
            body = body[:self.cut]
        nr = self.next_res
        if callable(nr):
            nr = nr(offsets, index)
        elif nr is None:
            nr = 0 if last else 1
        head = struct.pack(">HIIIII", self.planes_field, 1, 1,
                           1 if self.has_sel else 0,
                           1 if self.sel_mask is not None else 0, nr & 0xFFFFFFFF)
        return head + body

    def expected(self, w, h, pal):
        """[(suffix, grid)] of the PNGs this entry must give; empty for invalid entries."""
        if not self.valid or self.cut is not None:
            return []
        out = [("cicon_%dbit" % self.planes, colour_grid(self.pix, self.mask, self.planes, pal))]
        if self.has_sel:
            sm = self.sel_mask if self.sel_mask is not None else self.mask
            out.append(("cicon_%dbit_sel" % self.planes,
                        colour_grid(self.sel_pix, sm, self.planes, pal)))
        return out


class CIcon:
    def __init__(self, w, h, entries, count=None, spec=None, mono=None):
        self.w, self.h, self.entries = w, h, entries
        self.count = len(entries) if count is None else count
        self.spec = spec
        self.mono = mono or mono_default(w, h)

    def record(self, base):
        """Bytes of the CICONBLK record placed at file offset base; also the entry offsets."""
        w, h = self.w, self.h
        md, mm = self.mono
        ib = struct.pack(">IIIHHHHHHHHHHH", 0, 0, 0, 0, 0, 0, 0, 0, w, h, 0, 0, 0, 0)
        pre = ib + struct.pack(">I", self.count & 0xFFFFFFFF) + ob.pack_rows(md, w) + \
            ob.pack_rows(mm, w) + b"CICON TEST\0\0"
        offs, p = [], base + len(pre)
        for e in self.entries:
            offs.append(p)
            p += e.size(w, h)
        body = b"".join(e.to_bytes(w, h, offs, i, i == len(self.entries) - 1)
                        for i, e in enumerate(self.entries))
        return pre + body, offs


class CFile:
    pass


def build(objs, ext_table_off=None, rssize=None, rlen=None, table_end=-1):
    """objs: list of ("icon", data, mask) or ("cicon", CIcon). Returns a CFile.

    Fault knobs: ext_table_off / rssize / rlen replace the value in the extension array /
    header / array; table_end replaces the -1 that ends the colour icon table."""
    n = len(objs)
    icons = [o for o in objs if o[0] == "icon"]
    cics = [o[1] for o in objs if o[0] == "cicon"]
    obj_off = 36
    ib_off = obj_off + (n + 1) * 24
    pos = ib_off + 34 * len(icons)
    bitmaps, ibs = bytearray(), bytearray()
    for _, d, m in icons:
        w = len(d[0])
        mo = pos + len(bitmaps)
        mb, db = ob.pack_rows(m, w), ob.pack_rows(d, w)
        bitmaps += mb + db
        ibs += struct.pack(">IIIHHHHHHHHHHH", mo, mo + len(mb), 0, 0x1000, 0, 0, 0, 0,
                           w, len(d), 0, 0, 0, 0)
    imdata_off = pos
    tri_off = pos + len(bitmaps)
    ext_off = tri_off + 4
    table_off = ext_off + 12
    rec_base = table_off + 4 * (len(cics) + 1)
    recs, rec_off, entry_off = [], [], []
    p = rec_base
    for c in cics:
        rb, offs = c.record(p)
        rec_off.append(p)
        entry_off.append(offs)
        recs.append(rb)
        p += len(rb)
    total = p
    objb = bytearray(ob._obj(-1, 1, n, G_BOX, 0, 0, 0))
    ic = ci = 0
    spec_pos = {}
    for i, o in enumerate(objs):
        nxt = i + 2 if i + 1 < n else 0
        if o[0] == "icon":
            objb += ob._obj(nxt, -1, -1, G_ICON, ib_off + 34 * ic, len(o[1][0]), len(o[1]))
            ic += 1
        else:
            c = o[1]
            objb += ob._obj(nxt, -1, -1, G_CICON, ci if c.spec is None else c.spec, c.w, c.h)
            spec_pos[i + 1] = obj_off + (i + 1) * 24 + 12
            ci += 1
    hdr = struct.pack(">18H", 4, obj_off, 0, ib_off if icons else 0, 0, 0, 0, imdata_off, 0,
                      tri_off, n + 1, 1, 0, len(icons), 0, 0, 0,
                      ext_off if rssize is None else rssize)
    ext = struct.pack(">III", total if rlen is None else rlen,
                      table_off if ext_table_off is None else ext_table_off, 0)
    table = b"\0\0\0\0" * len(cics) + struct.pack(">I", table_end & 0xFFFFFFFF)
    blob = (hdr + bytes(objb) + bytes(ibs) + bytes(bitmaps) + struct.pack(">I", obj_off)
            + ext + table + b"".join(recs))
    assert len(blob) == total, (len(blob), total)
    f = CFile()
    f.blob, f.objs, f.ext_off, f.table_off = blob, objs, ext_off, table_off
    f.rec_off, f.entry_off, f.spec_pos, f.obj_off = rec_off, entry_off, spec_pos, obj_off
    return f


def expected(cf, pal):
    """{png name: RGBA grid} the product must write for the file (all valid objects)."""
    out = {}
    for i, o in enumerate(cf.objs):
        idx = i + 1
        if o[0] == "icon":
            out["%s_%d_icon.png" % (STEM, idx)] = ob.icon_expected(o[1], o[2])
        else:
            c = o[1]
            for e in c.entries:
                for suffix, grid in e.expected(c.w, c.h, pal):
                    out["%s_%d_%s.png" % (STEM, idx, suffix)] = grid
    return out


def patch(blob, off, fmt, val):
    b = bytearray(blob)
    struct.pack_into(fmt, b, off, val)
    return bytes(b)


# ---- ready-made valid entries and files ----------------------------------------

def entry_n(n, w=16, sel="distinct", h=None):
    """Entry with n planes and the default grids. sel: "distinct" (own selected data and
    mask), "samemask" (own selected data, the normal mask is used), None (no selected image)."""
    pix = default_pix(n, w, h)
    if sel is None:
        return Entry(n, pix, make_mask(pix, n, "a"))
    sp = sel_pix_of(pix, n)
    if sel == "distinct":
        return Entry(n, pix, make_mask(pix, n, "a"), sp, make_mask(sp, n, "b"))
    return Entry(n, pix, make_mask(pix, n, "a", extra=sp), sp, None)


def single(n, sel="distinct", w=16):
    e = entry_n(n, w, sel)
    return build([("cicon", CIcon(w, len(e.pix), [e]))])


def control_pix(w=16, h=4):
    """8-plane pixels whose pens are identical in both palettes under every mapping rule:
    pixel 0 (pen 0), 1 (pen 2), 2 (pen 3), 3 (pen 6), 4 (pen 4), 255 (pen 1)."""
    vals = (0, 1, 2, 3, 4, 255)
    return [[vals[(x + y) % len(vals)] for x in range(w)] for y in range(h)]


def control_file():
    pix = control_pix()
    sp = [[vals for vals in row[::-1]] for row in pix]
    e = Entry(8, pix, make_mask(pix, 8, "a"), sp, make_mask(sp, 8, "b"))
    return build([("cicon", CIcon(16, 4, [e]))])


def chain_height(ns):
    return max(max(4, (1 << n) // 16) for n in ns)


def chain(spec, w=16):
    """One CICONBLK whose chain has the entries spec = [(planes, sel), ...] (sel as in
    entry_n); all entries share one size, so the height is that of the deepest entry."""
    h = chain_height([n for n, _ in spec])
    return CIcon(w, h, [entry_n(n, w, s, h) for n, s in spec])


def chain_148():
    """Multi-depth chain 1, 4 and 8 planes, no selected images."""
    return build([("cicon", chain([(1, None), (4, None), (8, None)]))])


def mono_icon(n=0):
    """A mono G_ICON object for the objs list (16x8)."""
    d = [[1 if (x + y + n) % 3 == 0 else 0 for x in range(16)] for y in range(8)]
    m = [[0 if (x * 3 + y + n) % 7 == 0 else 1 for x in range(16)] for y in range(8)]
    return ("icon", d, m)
