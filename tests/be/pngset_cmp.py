"""Compare two folders of PNG files by content, not by name (AC-5: Linux against Atari).

GEMDOS shortens names to 8.3, so names are not compared. Each file gets a key: the
sha256 of its bytes (default, "byte for byte") or, with --pixels, the sha256 of its
decoded size and RGBA pixels (fully transparent pixels count as equal). The two key lists
are compared as multisets, sorted; counts are compared first.

Also checks the Linux names: two names that become the same 8.3 name on the Atari
(upper case, 8 characters of the stem, 3 of the extension) are a COLLISION and make the
run fail, because GEMDOS would silently overwrite one file with the other.

usage: pngset_cmp.py [--pixels] LINUX_DIR ATARI_DIR      exit 0 equal, 1 different, 2 usage
"""
import collections
import hashlib
import os
import sys

from PIL import Image


def short_name(name):
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    return (stem[:8] + ("." + ext[:3] if ext else "")).upper()


def key_of(path, pixels):
    if not pixels:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    im = Image.open(path).convert("RGBA")
    h = hashlib.sha256(b"%dx%d" % im.size)
    data = im.tobytes()
    for i in range(0, len(data), 4):
        px = data[i:i + 4]
        h.update(b"\0\0\0\0" if px[3] == 0 else px)
    return h.hexdigest()


def list_pngs(d):
    return sorted(n for n in os.listdir(d) if n.lower().endswith(".png"))


def collisions(names):
    seen = collections.defaultdict(list)
    for n in names:
        seen[short_name(n)].append(n)
    return {k: v for k, v in seen.items() if len(v) > 1}


def compare(linux_dir, atari_dir, pixels=False):
    """Return a list of problem strings; empty means equal."""
    problems = []
    ln, an = list_pngs(linux_dir), list_pngs(atari_dir)
    for short, names in sorted(collisions(ln).items()):
        problems.append("COLLISION: %s all become %s on GEMDOS" % (", ".join(names), short))
    if len(ln) != len(an):
        problems.append("COUNT: %d PNG files on Linux, %d on Atari" % (len(ln), len(an)))
    lk = collections.Counter(key_of(os.path.join(linux_dir, n), pixels) for n in ln)
    ak = collections.Counter(key_of(os.path.join(atari_dir, n), pixels) for n in an)
    only_l = lk - ak
    only_a = ak - lk
    if only_l or only_a:
        by_key = {key_of(os.path.join(linux_dir, n), pixels): n for n in ln}
        for k in sorted(only_l):
            problems.append("CONTENT: Linux file %s has no equal on Atari" % by_key[k])
        by_key_a = {key_of(os.path.join(atari_dir, n), pixels): n for n in an}
        for k in sorted(only_a):
            problems.append("CONTENT: Atari file %s has no equal on Linux" % by_key_a[k])
    return problems


def main(argv):
    pixels = "--pixels" in argv
    args = [a for a in argv if a != "--pixels"]
    if len(args) != 2:
        print(__doc__)
        return 2
    for d in args:
        if not os.path.isdir(d):
            print("not a directory: %s" % d)
            return 1
    problems = compare(args[0], args[1], pixels)
    for p in problems:
        print(p)
    if problems:
        print("DIFFERENT")
        return 1
    print("EQUAL: %d files" % len(list_pngs(args[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
