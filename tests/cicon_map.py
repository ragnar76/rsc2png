"""THE ONE PLACE for the two provisional layout rules of colour icon data.

Both are OPEN POINTS, not truths. Nothing outside this file may hard-code them: the
generator (rscgen_cicon.py) and the stub model product (cicon_model.py) import from here.
A tester with a real 8-plane file (T-0016) changes the rules here, and only here.

1. PEN_MAPPING: which VDI pen a pixel value of an icon with N planes (1..8) means.
   SPEC.md section 11 (P-0010): open. Rules offered here:
     "emutos"  (default) pixel value = hardware register number, pen = inverse of EmuTOS
               MAP_COL_ROM = {0,15,1,2,4,6,3,5,7,8,9,10,12,14,11,13} (pen -> register),
               black is the last register: pixel 2^N-1 = pen 1. For 8 planes pixels
               16..254 = pen (pixel). Source: docs/research/colour-icons.md section 5.
     "windom"  same, but for 8 planes pixels 16..254 = pen (pixel + 1) (WinDom, ibid.).
   Set it for a run with the environment variable RSCGEN_PEN_MAPPING=windom.
   ASSUMPTIONS recorded (no source rule exists): 3 planes use the same rule as 1, 2 and 4
   planes (pixels 0..6 through the inverse table, pixel 7 = pen 1); for 5..7 planes
   pixels 16..2^N-2 = pen (pixel) under both mappings. Pixel values whose pen differs
   between the sources, or for which no rule exists, are CONTESTED: pen_for() raises
   for them and the generator keeps them out of the visible pixels (mask 0):
     N >= 5 and pixel == 15; 5 <= N <= 7 and pixel == 2^N-1.
2. PLANE_LAYOUT: how the planes of one image lie in the file.
     "contiguous" (default, docs/research/colour-icons.md section 4): plane 0 whole image,
                  then plane 1, ... each plane is a mono bitmap of the icon size; pixel
                  value = sum of plane bit << plane number; MSB of a word = leftmost pixel.
     "interleaved" the reading of the old legacy code (unchecked): for every row all
                  planes one after the other.
   Set it with RSCGEN_PLANE_LAYOUT=interleaved.
"""
import os

PEN_MAPPING = os.environ.get("RSCGEN_PEN_MAPPING", "emutos")
PLANE_LAYOUT = os.environ.get("RSCGEN_PLANE_LAYOUT", "contiguous")
if PEN_MAPPING not in ("emutos", "windom"):
    raise SystemExit("RSCGEN_PEN_MAPPING must be emutos or windom")
if PLANE_LAYOUT not in ("contiguous", "interleaved"):
    raise SystemExit("RSCGEN_PLANE_LAYOUT must be contiguous or interleaved")

MAP_COL_ROM = (0, 15, 1, 2, 4, 6, 3, 5, 7, 8, 9, 10, 12, 14, 11, 13)   # pen -> hardware register
REG_TO_PEN = tuple(MAP_COL_ROM.index(r) for r in range(16))            # register -> pen


def contested(pixel, planes):
    """True where the pen of this pixel value is not decided by any source."""
    if planes >= 5 and pixel == 15:
        return True
    return 5 <= planes <= 7 and pixel == (1 << planes) - 1


def pen_for(pixel, planes, mapping=None):
    """VDI pen of a pixel value of an icon with 1..8 planes. Raises ValueError if contested."""
    mapping = mapping or PEN_MAPPING
    if not 1 <= planes <= 8 or not 0 <= pixel < (1 << planes):
        raise ValueError("pixel %d impossible with %d planes" % (pixel, planes))
    if contested(pixel, planes):
        raise ValueError("pixel %d with %d planes is contested" % (pixel, planes))
    if pixel == (1 << planes) - 1:
        return 1                                   # black is the last register
    if pixel < 15:
        return REG_TO_PEN[pixel]
    if mapping == "windom" and planes == 8:
        return pixel + 1
    return pixel
