"""The two 8-plane palettes (gem, nvdi) for the test oracle, read by our own parser.

Source: docs/research/palettes-8plane-dump.txt (the owner's exact dump of pal/gem.pal and
pal/nvdi.pal). Nothing here comes from the product (src/palette.c). Format of the dump:

  pal/gem.pal 1540 b'PA01'           <- header line of a table
  0 1000 1000 1000 [255, 255, 255]   <- pen, raw R G B (0..1000), [R, G, B] (0..255)
  ... 256 such lines per table, then the header line of the next table.

The oracle uses the bracketed 0..255 column, exactly as dumped. check_dump() proves the
column equals round-half-up(raw * 255 / 1000) for every entry, and that the table agrees
with the researcher's confirmed table in docs/research/palettes-8plane.md.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DUMP = os.path.join(ROOT, "docs", "research", "palettes-8plane-dump.txt")
NOTE = os.path.join(ROOT, "docs", "research", "palettes-8plane.md")

_HDR = re.compile(r"^pal/(\w+)\.pal 1540 b'PA01'$")
_ROW = re.compile(r"^(\d+) (\d+) (\d+) (\d+) \[(\d+), (\d+), (\d+)\]$")


def parse_dump(path=DUMP):
    """Returns {name: [(raw_rgb, rgb255) for pen 0..255]} with raw_rgb on the 0..1000 scale."""
    tabs, cur = {}, None
    for n, line in enumerate(open(path, encoding="ascii").read().splitlines(), 1):
        m = _HDR.match(line)
        if m:
            cur = tabs.setdefault(m.group(1), [])
            continue
        m = _ROW.match(line)
        if not m or cur is None:
            raise ValueError("%s:%d: unexpected line %r" % (path, n, line))
        v = [int(x) for x in m.groups()]
        if v[0] != len(cur):
            raise ValueError("%s:%d: pen %d out of order" % (path, n, v[0]))
        cur.append(((v[1], v[2], v[3]), (v[4], v[5], v[6])))
    for name, t in tabs.items():
        if len(t) != 256:
            raise ValueError("table %s has %d entries" % (name, len(t)))
    if sorted(tabs) != ["gem", "nvdi"]:
        raise ValueError("tables %s" % sorted(tabs))
    return tabs


_T = parse_dump()
PAL = {k: [e[1] for e in v] for k, v in _T.items()}   # name -> 256 x (r, g, b) on 0..255
RAW = {k: [e[0] for e in v] for k, v in _T.items()}   # name -> 256 x (r, g, b) on 0..1000


def rgb(pal, pen):
    return PAL[pal][pen]


def differing_pens():
    """Sorted list of pens at which the two palettes give a different RGB."""
    return [p for p in range(256) if PAL["gem"][p] != PAL["nvdi"][p]]


def check_dump():
    """Returns a list of problems (empty if the dump is sound)."""
    bad = []
    for name in ("gem", "nvdi"):
        for pen, (raw, c) in enumerate(_T[name]):
            want = tuple((v * 255 * 2 + 1000) // 2000 for v in raw)   # round half up
            if want != c:
                bad.append("%s pen %d: raw %s gives %s, dump column says %s" % (name, pen, raw, want, c))
    # the researcher's table: | pen | gem raw | gem 255 | nvdi raw | nvdi 255 | mark |
    note = open(NOTE, encoding="utf-8").read()
    if "[confirmed from the tables below" not in note:
        bad.append("palettes-8plane.md does not mark its tables confirmed")
    rows = re.findall(r"^\| (\d+) \| (\d+),(\d+),(\d+) \| (\d+),(\d+),(\d+) \| "
                      r"(\d+),(\d+),(\d+) \| (\d+),(\d+),(\d+) \| ([=x]) \|$", note, re.M)
    if len(rows) != 256:
        bad.append("note table has %d rows" % len(rows))
    for r in rows:
        pen = int(r[0])
        v = [int(x) for x in r[1:13]]
        if (tuple(v[0:3]), tuple(v[3:6])) != _T["gem"][pen] or (tuple(v[6:9]), tuple(v[9:12])) != _T["nvdi"][pen]:
            bad.append("pen %d differs between the dump and the note table" % pen)
        if (r[13] == "=") != (_T["gem"][pen][1] == _T["nvdi"][pen][1]):
            bad.append("pen %d: identical mark of the note is wrong" % pen)
    return bad
