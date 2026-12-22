"""Self-test of pngset_cmp.py without an emulator: it must pass equal sets whatever the
names, and fail for a differing pixel, a missing file, an extra file and a name collision."""
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CMP = os.path.join(HERE, "pngset_cmp.py")


def png(path, seed, flip=None, transp=None):
    im = Image.new("RGBA", (5, 4))
    px = im.load()
    for y in range(4):
        for x in range(5):
            px[x, y] = ((x * 40 + seed) % 256, (y * 60 + seed * 7) % 256, 128, 255)
    if flip:
        px[flip] = (px[flip][0] ^ 1, px[flip][1], px[flip][2], 255)
    if transp:
        px[transp] = transp_colour
    im.save(path)


transp_colour = (0, 0, 0, 0)


def run(a, b, *opt):
    p = subprocess.run([sys.executable, "-I", CMP, *opt, a, b], capture_output=True, text=True)
    return p.returncode, p.stdout


def main():
    bad = 0
    root = tempfile.mkdtemp()

    def case(name, want_rc, want_text, setup, *opt):
        nonlocal bad
        a, b = os.path.join(root, name, "linux"), os.path.join(root, name, "atari")
        os.makedirs(a)
        os.makedirs(b)
        setup(a, b)
        rc, out = run(a, b, *opt)
        ok = rc == want_rc and want_text in out
        print("%-26s %s (rc %d, %s)" % (name, "ok" if ok else "FAIL", rc, out.strip().splitlines()[-1] if out.strip() else ""))
        if not ok:
            print(out)
            bad += 1

    def same(a, b):
        for i in range(3):
            png(os.path.join(a, "pic%d_long_name.png" % i), i)
        # Atari names: shortened and in another order
        for i, n in ((2, "PICTURE0.PNG"), (0, "PICTURE1.PNG"), (1, "PICTURE2.PNG")):
            png(os.path.join(b, n), i)

    case("equal-other-names", 0, "EQUAL: 3", same)
    case("equal-other-names-pixels", 0, "EQUAL: 3", same, "--pixels")

    def pixel(a, b):
        same(a, b)
        png(os.path.join(b, "PICTURE0.PNG"), 1, flip=(2, 2))
    case("differing-pixel", 1, "CONTENT", pixel)
    case("differing-pixel-pixels", 1, "CONTENT", pixel, "--pixels")

    def missing(a, b):
        same(a, b)
        os.remove(os.path.join(b, "PICTURE1.PNG"))
    case("file-missing-on-atari", 1, "COUNT: 3 PNG files on Linux, 2 on Atari", missing)

    def extra(a, b):
        same(a, b)
        png(os.path.join(b, "EXTRA.PNG"), 9)
    case("extra-on-atari", 1, "COUNT: 3 PNG files on Linux, 4 on Atari", extra)

    def dup_missing(a, b):
        png(os.path.join(a, "one.png"), 1)
        png(os.path.join(a, "two.png"), 1)
        png(os.path.join(b, "ONE.PNG"), 1)
        png(os.path.join(b, "TWO.PNG"), 2)
    case("duplicate-content", 1, "CONTENT", dup_missing)

    def collide(a, b):
        png(os.path.join(a, "image_0001.png"), 1)
        png(os.path.join(a, "image_0002.png"), 2)
        png(os.path.join(b, "IMAGE_00.PNG"), 2)
    case("name-collision", 1, "COLLISION: image_0001.png, image_0002.png all become IMAGE_00.PNG", collide)

    def transparent(a, b):
        im = Image.new("RGBA", (2, 1), (1, 2, 3, 0))
        im.save(os.path.join(a, "T.png"))
        Image.new("RGBA", (2, 1), (9, 9, 9, 0)).save(os.path.join(b, "T.PNG"))
    case("transparent-bytes-differ", 1, "CONTENT", transparent)
    case("transparent-pixels-equal", 0, "EQUAL", transparent, "--pixels")

    shutil.rmtree(root)
    print("test_pngset_cmp: %s" % ("FAILED" if bad else "all cases ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
