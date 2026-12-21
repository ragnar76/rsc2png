"""Generator of broken and hostile .rsc files (corruption layer on a valid file).

Independent of the product. Builds one valid base file (a G_BOX root, one G_ICON,
one G_IMAGE, big-endian, vrsn 0) with a known layout and derives every broken
file from it by patching named fields. Everything is deterministic; the only
randomness is the fuzz set, seeded with FUZZ_SEED.

Each case is (name, aspect, mode, bytes, defect):
  mode "reject": FILE-LEVEL defect (SPEC.md section 5 'Error classes and exit
                 code': header or table); the whole file is refused, no PNG at all.
  mode "object": OBJECT-LEVEL defect; defect = list of (object index, type) of the
                 defective objects, e.g. [(2, "image")]; that object's PNG
                 <stem>_<index>_<type>.png must be absent, other PNGs are allowed.
  mode "safe":   the file is odd but arguably readable; the tool may accept or
                 refuse it (also partly), but must not crash, hang or trigger a sanitizer.
  defect is None except for mode "object" (assigned in add() inside cases()).
"""
import random
import struct

G_BOX, G_IMAGE, G_ICON = 20, 23, 31
FUZZ_SEED = 0x52534332  # "RSC2"
FUZZ_COUNT = 200

# Layout of the base file (byte offsets).
HDR = 0
OBJ = 36           # 3 objects of 24 bytes: root box, icon (1), image (2)
TRI = 108          # trindex: 1 entry
IB = 112           # ICONBLK, 34 bytes
BB = 146           # BITBLK, 14 bytes
MASK = 160         # 16x4 mask, 8 bytes
IDATA = 168        # 16x4 icon data, 8 bytes
IMDATA = 176       # 16x4 image data, 8 bytes
TOTAL = 184

# Header word index by name.
HW = dict(vrsn=0, object=1, tedinfo=2, iconblk=3, bitblk=4, frstr=5, string=6,
          imdata=7, frimg=8, trindex=9, nobs=10, ntree=11, nted=12, nib=13,
          nbb=14, nstring=15, nimages=16, rssize=17)


def base():
    """The valid file, 184 bytes: one G_ICON (object 1) and one G_IMAGE (object 2)."""
    hdr = struct.pack(">18H", 0, OBJ, MASK, IB, BB, TOTAL, TOTAL, IMDATA, MASK,
                      TRI, 3, 1, 0, 1, 1, 0, 0, TOTAL)
    root = struct.pack(">HHHHHHIHHHH", 0xFFFF, 1, 2, G_BOX, 0, 0, 0, 0, 0, 16, 8)
    icon = struct.pack(">HHHHHHIHHHH", 2, 0xFFFF, 0xFFFF, G_ICON, 0, 0, IB, 0, 0, 16, 4)
    image = struct.pack(">HHHHHHIHHHH", 0, 0xFFFF, 0xFFFF, G_IMAGE, 0, 0, BB, 0, 4, 16, 4)
    tri = struct.pack(">I", OBJ)
    ib = struct.pack(">IIIHHHHHHHHHHH", MASK, IDATA, 0, 0, 0, 0, 0, 0, 16, 4, 0, 0, 0, 0)
    bb = struct.pack(">IHHHHH", IMDATA, 2, 4, 0, 0, 1)
    pix = bytes([0xAA, 0x55] * 4)
    blob = hdr + root + icon + image + tri + ib + bb + pix * 3
    assert len(ib) == 34 and len(bb) == 14 and len(blob) == TOTAL, len(blob)
    return blob


def _p16(b, off, v):
    b = bytearray(b)
    struct.pack_into(">H", b, off, v & 0xFFFF)
    return bytes(b)


def _p32(b, off, v):
    b = bytearray(b)
    struct.pack_into(">I", b, off, v & 0xFFFFFFFF)
    return bytes(b)


def hdr(b, name, v):
    return _p16(b, 2 * HW[name], v)


# Field offsets inside the structures of the base file.
ICON_SPEC = OBJ + 24 + 12
IMG_SPEC = OBJ + 48 + 12
IB_PMASK, IB_PDATA, IB_W, IB_H = IB, IB + 4, IB + 22, IB + 24
BB_PDATA, BB_WB, BB_HL = BB, BB + 4, BB + 6


def cases():
    """List of (name, aspect, mode, bytes), deterministic."""
    v = base()
    out = []

    def add(name, aspect, mode, blob):
        # Classification (SPEC.md section 5 'Error classes and exit code'). The generator
        # "reject" calls below are file-level unless the case damages one object's own
        # structure or data: icon-*, bitblk-*, obj-spec-{icon,image}-* (not "safe") and
        # truncations that cut only bitmap data (n >= 160, after the BITBLK table) are
        # object-level. defect = list of (object index, type) that must have no PNG.
        defect = None
        if mode == "reject":
            if name.startswith(("icon-", "obj-spec-icon-")):
                mode, defect = "object", [(1, "icon")]
            elif name.startswith(("bitblk-", "obj-spec-image-")):
                mode, defect = "object", [(2, "image")]
            elif name.startswith("trunc-") and int(name[6:]) >= BB + 14:
                # 160..175: icon mask/data and image data cut; 176..183: image data cut
                mode = "object"
                defect = [(2, "image")] if int(name[6:]) >= IMDATA else [(1, "icon"), (2, "image")]
        out.append((name, aspect, mode, blob, defect))

    # --- RSHDR offsets (each one out of range; counts raised where an empty table is exempt)
    for f in ("object", "tedinfo", "iconblk", "bitblk", "frstr", "string", "imdata",
              "frimg", "trindex"):
        b = hdr(v, f, 0xFFF0)
        if f == "tedinfo":
            b = hdr(b, "nted", 1)
        if f == "frimg":
            b = hdr(b, "nimages", 1)
        add("hdr-off-%s-past-end" % f, "header offset beyond end", "reject", b)
    for f, n in (("object", "nobs"), ("iconblk", "nib"), ("bitblk", "nbb")):
        add("hdr-off-%s-in-header" % f, "table overlaps the header", "reject",
            hdr(v, f, 2))
    add("hdr-off-object-zero", "table overlaps the header", "reject", hdr(v, "object", 0))
    add("hdr-off-object-straddles-eof", "table straddles end of file", "reject",
        hdr(v, "object", TOTAL - 40))
    add("hdr-off-0xFFFF-nobs-0xFFFF", "16-bit overflow of offset + count*size", "reject",
        hdr(hdr(v, "object", 0xFFFF), "nobs", 0xFFFF))
    add("hdr-off-iconblk-overlaps-objects", "overlapping tables", "safe",
        hdr(v, "iconblk", OBJ))
    add("hdr-off-bitblk-overlaps-iconblk", "overlapping tables", "safe",
        hdr(v, "bitblk", IB))

    # --- counts
    for f in ("nobs", "ntree", "nib", "nbb", "nimages"):
        add("hdr-count-%s-0xFFFF" % f, "huge count", "reject", hdr(v, f, 0xFFFF))
    add("hdr-count-nted-0xFFFF", "huge count", "reject", hdr(v, "nted", 0xFFFF))
    add("hdr-count-nobs-0x7FFF", "huge count", "reject", hdr(v, "nobs", 0x7FFF))
    add("hdr-count-nobs-just-too-many", "count one past the file end", "reject",
        hdr(hdr(v, "object", TOTAL - 24 * 3 - 12), "nobs", 4))

    # --- object ob_spec
    for obj, off, tag in ((1, ICON_SPEC, "icon"), (2, IMG_SPEC, "image")):
        add("obj-spec-%s-far-outside" % tag, "ob_spec offset beyond end", "reject",
            _p32(v, off, 0xFFFFFFF0))
        add("obj-spec-%s-0x7FFFFFFF" % tag, "ob_spec offset beyond end", "reject",
            _p32(v, off, 0x7FFFFFFF))
        add("obj-spec-%s-straddles-eof" % tag, "ob_spec structure straddles end", "reject",
            _p32(v, off, TOTAL - 10))
        add("obj-spec-%s-into-header" % tag, "ob_spec points at the header", "safe",
            _p32(v, off, 0))
        add("obj-spec-%s-into-object-table" % tag, "ob_spec points at the objects", "safe",
            _p32(v, off, OBJ + 1))

    # --- icon fields
    add("icon-width-0", "icon width", "reject", _p16(v, IB_W, 0))
    add("icon-height-0", "icon height", "reject", _p16(v, IB_H, 0))
    add("icon-width-0xFFFF", "icon width", "reject", _p16(v, IB_W, 0xFFFF))
    add("icon-height-0xFFFF", "icon height", "reject", _p16(v, IB_H, 0xFFFF))
    add("icon-width-height-0xFFFF", "icon size memory bomb", "reject",
        _p16(_p16(v, IB_W, 0xFFFF), IB_H, 0xFFFF))
    add("icon-width-0x7FFF-height-0x7FFF", "icon size memory bomb", "reject",
        _p16(_p16(v, IB_W, 0x7FFF), IB_H, 0x7FFF))
    add("icon-width-17-odd", "icon odd width, data one word short", "safe", _p16(v, IB_W, 17))
    add("icon-width-1", "icon odd width", "safe", _p16(v, IB_W, 1))
    add("icon-width-huge-data-past-end", "icon data runs past end", "reject",
        _p16(v, IB_W, 0x4000))
    add("icon-data-off-past-end", "icon data offset", "reject", _p32(v, IB_PDATA, 0xFFFFFFF0))
    add("icon-data-off-0xFFFFFFFF", "icon data offset", "reject", _p32(v, IB_PDATA, 0xFFFFFFFF))
    add("icon-data-off-straddles-eof", "icon data offset", "reject",
        _p32(v, IB_PDATA, TOTAL - 2))
    add("icon-mask-off-past-end", "icon mask offset", "reject", _p32(v, IB_PMASK, 0xFFFFFFF0))
    add("icon-mask-off-0xFFFFFFFF", "icon mask offset", "reject", _p32(v, IB_PMASK, 0xFFFFFFFF))
    add("icon-mask-off-straddles-eof", "icon mask offset", "reject",
        _p32(v, IB_PMASK, TOTAL - 2))
    add("icon-data-off-into-header", "icon data offset", "safe", _p32(v, IB_PDATA, 0))
    add("icon-mask-off-into-header", "icon mask offset", "safe", _p32(v, IB_PMASK, 0))

    # --- bitblk fields
    add("bitblk-wb-0", "bitblk width", "reject", _p16(v, BB_WB, 0))
    add("bitblk-hl-0", "bitblk height", "reject", _p16(v, BB_HL, 0))
    add("bitblk-wb-0xFFFF", "bitblk width", "reject", _p16(v, BB_WB, 0xFFFF))
    add("bitblk-hl-0xFFFF", "bitblk height", "reject", _p16(v, BB_HL, 0xFFFF))
    add("bitblk-wb-hl-0xFFFF", "bitblk size memory bomb", "reject",
        _p16(_p16(v, BB_WB, 0xFFFF), BB_HL, 0xFFFF))
    add("bitblk-wb-odd-3", "bitblk odd width in bytes", "safe", _p16(v, BB_WB, 3))
    add("bitblk-wb-0x4000-data-past-end", "bitblk data runs past end", "reject",
        _p16(v, BB_WB, 0x4000))
    add("bitblk-data-off-past-end", "bitblk data offset", "reject", _p32(v, BB_PDATA, 0xFFFFFFF0))
    add("bitblk-data-off-0xFFFFFFFF", "bitblk data offset", "reject",
        _p32(v, BB_PDATA, 0xFFFFFFFF))
    add("bitblk-data-off-straddles-eof", "bitblk data offset", "reject",
        _p32(v, BB_PDATA, TOTAL - 2))
    add("bitblk-data-off-into-header", "bitblk data offset", "safe", _p32(v, BB_PDATA, 0))

    # --- truncation at every length (covers every header word, table and data boundary)
    for n in range(0, TOTAL):
        add("trunc-%03d" % n, "truncation", "reject", v[:n])
    # odd sizes: one extra byte appended is harmless but must not crash
    add("odd-size-plus-1", "odd file size", "safe", v + b"\0")
    add("empty-file", "zero-length file", "reject", b"")

    # --- fuzz: random byte changes, seeded
    rnd = random.Random(FUZZ_SEED)
    for i in range(FUZZ_COUNT):
        b = bytearray(v)
        while bytes(b) == v:  # the damage must change at least one byte
            for _ in range(rnd.randint(1, 4)):
                b[rnd.randrange(TOTAL)] = rnd.choice((0x00, 0xFF, 0x80, 0x7F, rnd.randrange(256)))
        add("fuzz-%03d" % i, "random corruption (seed 0x%X)" % FUZZ_SEED, "safe", bytes(b))
    return out
