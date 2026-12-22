"""Synthetic .rsc files for the Atari product run (T-0018): writes <id>.RSC into a folder.

usage: gen_synth.py OUTDIR     (prints one line per file: id, description)
Files come from the generators in tests/ (rscgen*.py), independent of the product. The
colour icon files cover 1 to 8 planes; two files carry an entry with more than 8 planes
(clarification A1: exit code, PNG set and message presence must equal on Atari and Linux).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rscgen  # noqa: E402
import rscgen_cicon as g  # noqa: E402
import rscgen_objs as ob  # noqa: E402


def cases():
    out = []
    blob, _ = rscgen.mono_icon_rsc(rscgen.checker(16, 8), rscgen.full(16, 8))
    out.append(("S01", "mono icon 16x8", blob))
    out.append(("S02", "mono icon partly masked", ob.partly_masked_icon()[0]))
    out.append(("S03", "image 20 px wide (stride 4)", ob.odd_width_image()[0]))
    out.append(("S04", "icon, image, icon", ob.mixed_three()[0]))
    out.append(("S05", "free image only", ob.free_image_only()[0]))
    out.append(("S06", "image object plus free image", ob.mixed_with_free_image()[0]))
    out.append(("S07", "chain 1..8 planes, distinct selected images", g.build(
        [("cicon", g.chain([(n, "distinct") for n in range(1, 9)]))]).blob))
    out.append(("S08", "chain 1, 4, 8 planes, no selected image", g.chain_148().blob))
    out.append(("S09", "mono, chain 1/2/4/8 mixed selected, mono", g.build(
        [g.mono_icon(0), ("cicon", g.chain([(1, "distinct"), (2, None), (4, "samemask"),
                                           (8, "distinct")])), g.mono_icon(1)]).blob))
    out.append(("S10", "8 planes control pens", g.control_file().blob))
    out.append(("S11", "4 planes 32 px wide", g.single(4, "distinct", 32).blob))
    for n in range(1, 9):
        out.append(("S%02d" % (11 + n), "single %d plane colour icon" % n, g.single(n).blob))
    e4 = g.entry_n(4, 16, "distinct", 16)
    e8 = g.entry_n(8, 16, "samemask", 16)
    for n, tag in ((9, "S20"), (32, "S21")):
        en = g.Entry(n, sel_pix=True if n % 2 else None)
        cf = g.build([g.mono_icon(0), ("cicon", g.CIcon(16, 16, [e4, en, e8])), g.mono_icon(1)])
        out.append((tag, "over 8 planes: chain 4, %d, 8 between two mono icons" % n, cf.blob))
    out.append(("S22", "over 8 planes: only entry has 16 planes", g.build(
        [("cicon", g.CIcon(16, 4, [g.Entry(16)]))]).blob))
    out.append(("S23", "object-less file (nothing to export)", ob.object_less()))
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    os.makedirs(argv[1], exist_ok=True)
    for cid, desc, blob in cases():
        with open(os.path.join(argv[1], cid + ".RSC"), "wb") as f:
            f.write(blob)
        print(cid, desc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
