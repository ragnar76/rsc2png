"""Generator for synthetic .rsc files with several kinds of objects (big-endian, vrsn 0).

Independent of the product. Layout and polarity follow docs/research/core-format.md:
  F1  header: 18 big-endian words (vrsn, object, tedinfo, iconblk, bitblk, frstr,
      string, imdata, frimg, trindex, nobs, ntree, nted, nib, nbb, nstring,
      nimages, rssize); gemlib order: nstring BEFORE nimages.
  F3  OBJECT is 24 bytes, type G_IMAGE 23 / G_ICON 31; ob_spec of both is a
      file offset to the BITBLK / ICONBLK.
  F4  ICONBLK is 34 bytes (pmask, pdata, ptext offsets, then 11 words).
  F5  BITBLK is 14 bytes; width is bi_wb BYTES (even), so an image is always
      bi_wb*8 pixels wide; padding bits are 0.
  F6  MSB of a 16-bit word is the leftmost pixel; rows padded to whole words;
      mask bit 1 = opaque; data bit 1 = black (owner decision for mono output:
      black/white; image data bit 0 = white, image has no mask and is opaque).
  F7  free images: rsh_frimg = offset of a table of rsh_nimages 32-bit file
      offsets to BITBLKs in the normal BITBLK array; not referenced by objects.
  F9  object-less file: nobs 0, tables of objects/tedinfo/iconblk may all point
      to the same offset (36); only strings.
Every builder returns (rsc_bytes, expected) where expected is a list of RGBA grids,
one per exported PNG that the file must yield (object order, then free images).
"""
import struct

G_BOX, G_IMAGE, G_ICON = 20, 23, 31
BLACK, WHITE, CLEAR = (0, 0, 0, 255), (255, 255, 255, 255), (0, 0, 0, 0)


def pack_rows(rows, width_px):
    out = bytearray()
    wb = ((width_px + 15) // 16) * 2
    for r in rows:
        row = bytearray(wb)
        for x, v in enumerate(r):
            if v:
                row[x // 8] |= 0x80 >> (x % 8)
        out += row
    return bytes(out)


def icon_expected(data, mask):
    return [[(BLACK if d else WHITE) if m else CLEAR for d, m in zip(dr, mr)]
            for dr, mr in zip(data, mask)]


def image_expected(rows, width_px):
    """BITBLK image: bi_wb*8 pixels wide, opaque, bit 1 black, padding bits white."""
    w = ((width_px + 15) // 16) * 16
    return [[BLACK if (x < len(r) and r[x]) else WHITE for x in range(w)] for r in rows]


def _obj(nxt, head, tail, typ, spec, w, h):
    return struct.pack(">HHHHHHIHHHH", nxt & 0xFFFF, head & 0xFFFF, tail & 0xFFFF,
                       typ, 0, 0, spec, 0, 0, w, h)


def build(objects, free_images=()):
    """objects: list of ("icon", data, mask) or ("image", rows, width_px).
    free_images: list of (rows, width_px) not referenced by any object.
    One tree: a root G_BOX holding the objects as children (none if objects is empty,
    then no object table at all)."""
    n = len(objects)
    nobs = n + 1 if n else 0
    # blocks: iconblks, bitblks, bitmap data, frimg table, trindex
    icons = [o for o in objects if o[0] == "icon"]
    bitblk_src = [(o[1], o[2]) for o in objects if o[0] == "image"] + list(free_images)
    obj_off = 36
    ib_off = obj_off + nobs * 24
    bb_off = ib_off + len(icons) * 34
    pos = bb_off + len(bitblk_src) * 14
    bitmaps, icon_ptrs, bb_ptrs = bytearray(), [], []
    for _, d, m in icons:
        w = len(d[0])
        icon_ptrs.append((pos + len(bitmaps), pack_rows(m, w), pack_rows(d, w)))
        bitmaps += pack_rows(m, w)
        bitmaps += pack_rows(d, w)
    imdata_off = pos
    bb_data = []
    for rows, w in bitblk_src:
        bb_data.append((pos + len(bitmaps), w, len(rows)))
        bitmaps += pack_rows(rows, w)
    pos += len(bitmaps)
    frimg_off = pos if free_images else 0
    pos += 4 * len(free_images)
    tri_off = pos if n else 0
    pos += 4 if n else 0
    total = pos
    ibs = bytearray()
    ii = 0
    for _, d, m in icons:
        w, h = len(d[0]), len(d)
        mask_off = icon_ptrs[ii][0]
        data_off = mask_off + len(icon_ptrs[ii][1])
        ibs += struct.pack(">IIIHHHHHHHHHHH", mask_off, data_off, 0, 0x1000, 0, 0, 0, 0, w, h, 0, 0, 0, 0)
        ii += 1
    bbs = bytearray()
    for off, w, h in bb_data:
        bbs += struct.pack(">IHHHHH", off, ((w + 15) // 16) * 2, h, 0, 0, 1)
    objs = bytearray()
    if n:
        objs += _obj(-1, 1, n, G_BOX, 0, 0, 0)
        ic = bi = 0
        for i, o in enumerate(objects):
            nxt = i + 2 if i + 1 < n else 0
            if o[0] == "icon":
                d = o[1]
                objs += _obj(nxt, -1, -1, G_ICON, ib_off + ic * 34, len(d[0]), len(d))
                ic += 1
            else:
                objs += _obj(nxt, -1, -1, G_IMAGE, bb_off + bi * 14, o[2], len(o[1]))
                bi += 1
    nimg_objs = sum(1 for o in objects if o[0] == "image")
    frtab = b"".join(struct.pack(">I", bb_off + (nimg_objs + k) * 14)
                     for k in range(len(free_images)))
    hdr = struct.pack(">18H", 0, obj_off if n else 0, 0, ib_off if icons else 0,
                      bb_off if bitblk_src else 0, 0, 0, imdata_off, frimg_off, tri_off,
                      nobs, 1 if n else 0, 0, len(icons), len(bitblk_src), 0,
                      len(free_images), total)
    blob = hdr + objs + bytes(ibs) + bytes(bbs) + bytes(bitmaps) + frtab
    if n:
        blob += struct.pack(">I", obj_off)
    assert len(blob) == total, (len(blob), total)
    expected = []
    for o in objects:
        expected.append(icon_expected(o[1], o[2]) if o[0] == "icon" else image_expected(o[1], o[2]))
    for rows, w in free_images:
        expected.append(image_expected(rows, w))
    return blob, expected


def object_less():
    """Valid header, no objects, no images; one free string (like rsrc/thgtxt*.rsc, F9).
    rsh_object, rsh_tedinfo and rsh_iconblk all point to 36."""
    hdr = struct.pack(">18H", 0, 36, 36, 36, 0, 36, 40, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 44)
    return hdr + struct.pack(">I", 40) + b"Hi\x00\x00"


# ---- ready-made files -------------------------------------------------------

def _grid(w, h, f):
    return [[1 if f(x, y) else 0 for x in range(w)] for y in range(h)]


def partly_masked_icon():
    """16x8 icon: diagonal data, mask opaque on the left 10 columns plus a hole in the middle row."""
    data = _grid(16, 8, lambda x, y: x == y or x == 15 - y)
    mask = _grid(16, 8, lambda x, y: x < 10 and not (y == 4 and 3 <= x <= 5))
    return build([("icon", data, mask)])


def odd_width_image():
    """G_IMAGE drawn 20 px wide: bi_wb = 4, so the PNG is 32 px wide (F5), padding white."""
    rows = _grid(20, 5, lambda x, y: (x * 3 + y) % 4 == 0 or x == 19)
    return build([("image", rows, 20)])


def mixed_three():
    """3 objects: 16x8 icon (partly masked), 20 px wide image (-> 32), 20x6 icon (stride 4 bytes)."""
    i1d = _grid(16, 8, lambda x, y: (x + y) % 3 == 0)
    i1m = _grid(16, 8, lambda x, y: x % 5 != 0)
    img = _grid(20, 5, lambda x, y: x == y or x == 19)
    i2d = _grid(20, 6, lambda x, y: y % 2 == 0 or x == 19)
    i2m = _grid(20, 6, lambda x, y: x >= 2)
    return build([("icon", i1d, i1m), ("image", img, 20), ("icon", i2d, i2m)])


def free_image_only():
    rows = _grid(16, 4, lambda x, y: x % 2 == y % 2)
    return build([], [(rows, 16)])


def mixed_with_free_image():
    img = _grid(16, 3, lambda x, y: x < 4)
    free = _grid(16, 4, lambda x, y: x % 2 == y % 2)
    return build([("image", img, 16)], [(free, 16)])
