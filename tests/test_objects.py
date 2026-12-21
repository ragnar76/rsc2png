"""Cases for mono icons, G_IMAGE, free images, several objects and object-less files (T-0002).

Called from run_tests.py (selftest() and product_tests(binary)). Uses only the PNG count and
PNG content, never output file names (names are shortened on the Atari).
Expected grids come from tests/rscgen_objs.py, independent of the product.
"""
import glob
import os
import subprocess
import tempfile

import count_objects
import pngcmp
import rscgen_objs as g

CASES = [
    # name, builder, ACs it covers
    ("partly masked mono icon", g.partly_masked_icon),
    ("G_IMAGE 20 px wide (bi_wb 4)", g.odd_width_image),
    ("3 mixed objects", g.mixed_three),
    ("free image only", g.free_image_only),
    ("image object plus free image", g.mixed_with_free_image),
]


def _run(binary, args, cwd):
    try:
        return subprocess.run([binary] + args, cwd=cwd, capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        return None


def match(pngs, expected):
    """Match PNG files to expected grids by content, order independent.
    Returns (None, leftover_pngs) or (message, leftover)."""
    loaded = [(p, pngcmp.load_rgba(p)) for p in pngs]
    for i, exp in enumerate(expected):
        for j, (p, got) in enumerate(loaded):
            if pngcmp.diff(got, exp) is None:
                del loaded[j]
                break
        else:
            return "expected image %d (%dx%d) not found among %d PNG" % (
                i, len(exp[0]), len(exp), len(pngs)), loaded
    return None, loaded


def selftest(check):
    for name, f in CASES:
        blob, exp = f()
        c = count_objects.count_objects(blob)
        check("selftest objects: %s parses (%d object, %d expected PNG)" % (name, sum(c.values()), len(exp)),
              sum(c.values()) + (1 if "free" in name else 0) == len(exp), str(c))
    blob, exp = g.mixed_three()
    check("selftest objects: mixed file counts 2 icons and 1 image",
          count_objects.count_objects(blob) == {"image": 1, "icon": 2, "cicon": 0})
    check("selftest objects: object-less file has zero objects",
          sum(count_objects.count_objects(g.object_less()).values()) == 0)
    # alpha and polarity in the expected grids
    _, e = g.partly_masked_icon()
    flat = [px for row in e[0] for px in row]
    check("selftest objects: expected icon has transparent, black and white pixels",
          g.CLEAR in flat and g.BLACK in flat and g.WHITE in flat)
    _, e = g.odd_width_image()
    check("selftest objects: 20 px image expands to 32 px, opaque",
          len(e[0][0]) == 32 and all(px[3] == 255 for row in e[0] for px in row))
    # the matcher must detect a wrong pixel and a missing image
    with tempfile.TemporaryDirectory() as d:
        blob, exp = g.mixed_three()
        for k, grid in enumerate(exp):
            pngcmp.write_png(os.path.join(d, "x%d.png" % k), grid)
        pngs = sorted(glob.glob(os.path.join(d, "*.png")))
        check("selftest objects: matcher accepts correct PNGs in any order",
              match(pngs[::-1], exp)[0] is None)
        check("selftest objects: matcher reports a missing PNG", match(pngs[:2], exp)[0] is not None)
        bad = [[px for px in row] for row in exp[0]]
        bad[0][0] = (9, 9, 9, 255)
        pngcmp.write_png(pngs[0], bad)
        check("selftest objects: matcher detects one wrong pixel", match(pngs, exp)[0] is not None)


def product_tests(binary, check):
    tag = os.path.basename(binary)
    with tempfile.TemporaryDirectory() as d:
        for name, f in CASES:
            blob, expected = f()
            p = os.path.join(d, "t.rsc")
            open(p, "wb").write(blob)
            out = os.path.join(d, "out_" + str(abs(hash(name))))
            r = _run(binary, ["-o", out, p], d)
            pngs = sorted(glob.glob(os.path.join(out, "*.png")))
            n_obj = sum(count_objects.count_objects(blob).values())
            free = len(expected) - n_obj
            ok = r is not None and r.returncode == 0
            if name == "3 mixed objects":
                check("AC-1 %s: %s: PNG count equals object count (%d)" % (tag, name, n_obj),
                      ok and len(pngs) == n_obj, "exit %s, %d png" % (None if r is None else r.returncode, len(pngs)))
            if free:
                check("AC-1 %s: %s: free image gives %d additional PNG (count only)" % (tag, name, free),
                      ok and len(pngs) == n_obj + free,
                      "exit %s, %d png, expected %d" % (None if r is None else r.returncode, len(pngs), n_obj + free))
                # free image: only the PNG count is asserted; check object PNGs by content
                expected_objs = expected[:n_obj]
            else:
                expected_objs = expected
            if expected_objs:
                msg, _ = match(pngs, expected_objs) if pngs else ("no PNG written", None)
                check("AC-2/AC-4 %s: %s: pixel-exact incl. alpha" % (tag, name), ok and msg is None, msg or "")
            if not free and name != "3 mixed objects":
                check("AC-1 %s: %s: PNG count equals object count" % (tag, name),
                      ok and len(pngs) == len(expected), "%d png" % len(pngs))
        # owner decision: object-less .rsc -> message on stderr, non-zero exit, no PNG
        p = os.path.join(d, "empty.rsc")
        open(p, "wb").write(g.object_less())
        out = os.path.join(d, "out_empty")
        r = _run(binary, ["-o", out, p], d)
        pngs = glob.glob(os.path.join(out, "*.png"))
        check("owner %s: object-less file -> message on stderr, non-zero exit, no PNG" % tag,
              r is not None and r.returncode != 0 and bool(r.stderr) and not pngs and
              r.returncode in (1, 2) and not r.stderr.startswith(b"=="),
              "" if r is None else "exit %d, %d png" % (r.returncode, len(pngs)))
