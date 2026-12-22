"""Generator of large synthetic .rsc files for the limit tests (T-0024). Independent of the product.

tests/rscgen_objs.py cannot build files of 10000+ objects or 4097+ free images: its layout puts
every table after the object table, and the 16-bit header offsets then overflow. This generator
orders the sections so that every 16-bit header OFFSET stays below 64 KB and only the object
table END lies beyond. Layout from docs/research/core-format.md (F1, F3, F5, F6, F7): header of
18 big-endian words, 16-bit offsets and counts; OBJECT 24 bytes with a 32-bit ob_spec; BITBLK
14 bytes with a 32-bit bi_pdata; free image table of 32-bit BITBLK offsets.

many_images(n): header | trindex (4) | NBB BITBLKs | NBB image rows (2 bytes each) | object table
    (root G_BOX + n G_IMAGE objects, 24 bytes each, extends past 64 KB for n >= 2700).
    Object i (1-based) uses BITBLK (i-1) % NBB; BITBLK p is a 16x1 image whose data bytes are
    p, p (so every p of 0..255 gives another PNG).
many_free(n): header | free image table (n x 4) | n image rows (2 bytes) | n BITBLKs.
    No objects. Free image k is a 16x1 image with data word k (distinct for k < 65536).

Header rules these files bend (the product's reader does not check them; the real format
asks for them):
  * rsh_rssize is 16 bits. It would hold the file length; for files above 65535 bytes it is
    written as (length & 0xFFFF), i.e. truncated and inconsistent with the file size. Not
    avoidable: a file this long cannot state its length in one 16-bit word.
  * many_images: the object table is the last section (its end lies beyond 64 KB). The 16-bit
    offsets of all other sections (trindex, bitblk, imdata) are below 64 KB; rsh_object, the
    start of the table, is below 64 KB too (4136). The section order differs from the usual
    one (objects first); nothing in the format fixes the order, only the offsets.
  * many_images: rsh_trindex points to a tree root whose children (ob_next chain 1..n) are all
    n objects; ob_head/ob_tail/ob_next are 16 bit and n < 65535 so they fit.
  * many_free: no objects (rsh_nobs 0), the free image table is first. All offsets below 64 KB
    for n = 4097 (the last section, the BITBLKs, starts at 24618); rsh_rssize is truncated
    (81976 & 0xFFFF).
  * the shared BITBLKs: many objects use the same BITBLK (NBB = 256 of them); allowed by the
    format (ob_spec is just an offset).
Expected output is computed here: expected_images(n) / expected_free(n) give the pattern index
of every exportable item in write order; grid(pattern) gives the pixels.
"""
import struct

import rscgen_objs as ob

NBB = 256
G_BOX, G_IMAGE = ob.G_BOX, ob.G_IMAGE


def row_bits(word):
    """16 pixels of one image row, bit 1 = black, MSB leftmost."""
    return [(word >> (15 - x)) & 1 for x in range(16)]


def grid(word):
    """Expected RGBA grid of a 16x1 image with data word `word`."""
    return ob.image_expected([row_bits(word)], 16)


def pattern_word(p):
    return ((p & 0xFF) << 8) | (p & 0xFF)


def _hdr(words, total):
    return struct.pack(">18H", *words[:17], total & 0xFFFF)


def many_images(n, nbb=NBB):
    """File with n G_IMAGE objects in one tree. Returns (blob, patterns): patterns[i] is the
    pattern (0..nbb-1) of object i+1 in object order = write order."""
    tri_off = 36
    bb_off = 40
    im_off = bb_off + nbb * 14
    obj_off = im_off + nbb * 2
    nobs = n + 1
    total = obj_off + nobs * 24
    assert obj_off < 0x10000 and nobs < 0xFFFF
    bbs, data = bytearray(), bytearray()
    for p in range(nbb):
        bbs += struct.pack(">IHHHHH", im_off + 2 * p, 2, 1, 0, 0, 1)
        data += struct.pack(">H", pattern_word(p))
    objs = bytearray(ob._obj(-1, 1 if n else -1, n if n else -1, G_BOX, 0, 0, 0))
    pats = []
    for i in range(1, nobs):
        p = (i - 1) % nbb
        pats.append(p)
        objs += ob._obj(i + 1 if i < n else 0, -1, -1, G_IMAGE, bb_off + 14 * p, 16, 1)
    hdr = _hdr([0, obj_off, 0, 0, bb_off, 0, 0, im_off, 0, tri_off, nobs, 1, 0, 0, nbb, 0, 0], total)
    blob = hdr + struct.pack(">I", obj_off) + bytes(bbs) + bytes(data) + bytes(objs)
    assert len(blob) == total, (len(blob), total)
    return blob, pats


def many_free(n):
    """File with n free images (valid pointers, no objects). Returns (blob, words): words[k] is
    the data word of free image k (k < 65536)."""
    assert n < 0x10000
    fr_off = 36
    im_off = fr_off + 4 * n
    bb_off = im_off + 2 * n
    total = bb_off + 14 * n
    tab = b"".join(struct.pack(">I", bb_off + 14 * k) for k in range(n))
    data = b"".join(struct.pack(">H", k) for k in range(n))
    bbs = b"".join(struct.pack(">IHHHHH", im_off + 2 * k, 2, 1, 0, 0, 1) for k in range(n))
    hdr = _hdr([0, 0, 0, 0, bb_off, 0, 0, im_off, fr_off, 0, 0, 0, 0, 0, n, 0, n], total)
    blob = hdr + tab + data + bbs
    assert len(blob) == total
    return blob, list(range(n))


def big_image(w=2048, h=2048):
    """BITBLK file with `count` G_IMAGE objects is built by many_big(); this gives the data bytes
    of one w x h image: byte (x, y) = (13 * x + 7 * y) & 0xFF (every row differs)."""
    wb = w // 8
    return b"".join(bytes((13 * x + 7 * y) & 0xFF for x in range(wb)) for y in range(h))


def many_big(count, w=2048, h=2048):
    """`count` G_IMAGE objects all using ONE BITBLK of w x h pixels (data shared, file ~ 0.5 MB).
    rsh_rssize truncated as above; the image data (32-bit bi_pdata) is the last section and ends
    beyond 64 KB, all 16-bit offsets are below 64 KB. Returns the blob; expected_big gives the PNG bytes."""
    wb = w // 8
    assert w % 16 == 0
    tri_off, bb_off = 36, 40
    obj_off = bb_off + 14
    nobs = count + 1
    im_off = obj_off + nobs * 24
    total = im_off + wb * h
    objs = bytearray(ob._obj(-1, 1, count, G_BOX, 0, 0, 0))
    for i in range(1, nobs):
        objs += ob._obj(i + 1 if i < count else 0, -1, -1, G_IMAGE, bb_off, w, h)
    hdr = _hdr([0, obj_off, 0, 0, bb_off, 0, 0, im_off, 0, tri_off, nobs, 1, 0, 0, 1, 0, 0], total)
    return (hdr + struct.pack(">I", obj_off) + struct.pack(">IHHHHH", im_off, wb, h, 0, 0, 1)
            + bytes(objs) + big_image(w, h))


def expected_big(w=2048, h=2048):
    """RGBA bytes of the image of many_big (bit 1 black, MSB left, opaque), computed per byte."""
    table = [b"".join(b"\x00\x00\x00\xff" if (v >> (7 - k)) & 1 else b"\xff\xff\xff\xff"
                      for k in range(8)) for v in range(256)]
    return b"".join(table[b] for b in big_image(w, h))
