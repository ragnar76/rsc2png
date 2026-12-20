"""Exact pixel comparison of a PNG file with an expected RGBA grid (no tolerance)."""
from PIL import Image


def load_rgba(path):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    px = im.load()
    return [[px[x, y] for x in range(w)] for y in range(h)]


def diff(actual, expected):
    """Return None if equal, otherwise a short description of the first difference."""
    if len(actual) != len(expected) or (actual and len(actual[0]) != len(expected[0])):
        return "size differs: %s vs %s" % (
            (len(actual[0]) if actual else 0, len(actual)),
            (len(expected[0]) if expected else 0, len(expected)))
    for y, (ra, re_) in enumerate(zip(actual, expected)):
        for x, (a, e) in enumerate(zip(ra, re_)):
            # fully transparent pixels count as equal whatever their colour
            if a[3] == 0 and e[3] == 0:
                continue
            if a != e:
                return "pixel (%d,%d): got %s, expected %s" % (x, y, a, e)
    return None


def write_png(path, grid):
    h, w = len(grid), len(grid[0])
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = grid[y][x]
    im.save(path)
