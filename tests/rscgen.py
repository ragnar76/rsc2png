"""Builds small synthetic GEM .rsc files with known pixels (big-endian, vrsn 0).

The expected image is computed here, independently of the product, from the
pixel grid that is encoded into the file.
NOTE: the bit polarity (mask bit 1 = opaque, data bit 1 = black) is taken from
the legacy code and still has to be confirmed by the researcher against
ref/tos.hyp/tos_hyp.pdf (see docs/test-plan.md, open points).
"""
import struct

G_IMAGE, G_ICON = 23, 31


def _pack_rows(rows, width):
    """rows: list of lists of 0/1. Returns bytes, rows padded to 16 bits, MSB first."""
    out = bytearray()
    wb = ((width + 15) // 16) * 2
    for r in rows:
        row = bytearray(wb)
        for x, v in enumerate(r):
            if v:
                row[x // 8] |= 0x80 >> (x % 8)
        out += row
    return bytes(out)


def mono_icon_rsc(data, mask):
    """data/mask: equal-sized grids (list of rows of 0/1). One G_ICON, one tree.

    Returns (rsc_bytes, expected_rgba) with expected_rgba a list of rows of
    (r, g, b, a) tuples.
    """
    h, w = len(data), len(data[0])
    hdr_len, obj_len, ib_len = 36, 24, 34
    obj_off = hdr_len
    # object 0: root box (type 20 G_BOX), object 1: the icon
    ib_off = obj_off + 2 * obj_len
    mask_b, data_b = _pack_rows(mask, w), _pack_rows(data, w)
    mask_off = ib_off + ib_len
    data_off = mask_off + len(mask_b)
    tri_off = data_off + len(data_b)
    total = tri_off + 4
    hdr = struct.pack(">18H", 0, obj_off, 0, ib_off, 0, 0, 0, 0, 0, tri_off,
                      2, 1, 0, 1, 0, 0, 0, total)
    root = struct.pack(">HHHHHHIHHHH", 0xFFFF, 1, 1, 20, 0, 0, 0, 0, 0, w, h)
    icon = struct.pack(">HHHHHHIHHHH", 0, 0xFFFF, 0xFFFF, G_ICON, 0, 0, ib_off, 0, 0, w, h)
    ib = struct.pack(">IIIHHHHHHHHHHH", mask_off, data_off, 0, 0, 0, 0, 0, 0, w, h, 0, 0, 0, 0)
    assert len(ib) == ib_len
    tri = struct.pack(">I", obj_off)
    blob = hdr + root + icon + ib + mask_b + data_b + tri
    assert len(blob) == total, (len(blob), total)
    expected = [[((0, 0, 0, 255) if data[y][x] else (255, 255, 255, 255)) if mask[y][x]
                 else (0, 0, 0, 0) for x in range(w)] for y in range(h)]
    return blob, expected


def checker(w, h):
    return [[(x + y) % 2 for x in range(w)] for y in range(h)]


def full(w, h, v=1):
    return [[v] * w for _ in range(h)]
