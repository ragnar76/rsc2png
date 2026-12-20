"""Independent oracle for AC-1: counts G_IMAGE, G_ICON and G_CICON objects of an .rsc.

Written without any code of the product. Reads the object table of the file.
"""
import struct

G_IMAGE, G_ICON, G_CICON = 23, 31, 33


def count_objects(data):
    """Return {'image': n, 'icon': n, 'cicon': n} for the bytes of an .rsc file."""
    if len(data) < 36:
        raise ValueError("file shorter than the 36-byte header")
    h = struct.unpack(">18H", data[:36])
    obj_off, nobs = h[1], h[10]
    if obj_off + nobs * 24 > len(data):
        raise ValueError("object table lies outside the file")
    counts = {"image": 0, "icon": 0, "cicon": 0}
    for i in range(nobs):
        t = struct.unpack(">H", data[obj_off + i * 24 + 6: obj_off + i * 24 + 8])[0] & 0xFF
        if t == G_IMAGE:
            counts["image"] += 1
        elif t == G_ICON:
            counts["icon"] += 1
        elif t == G_CICON:
            counts["cicon"] += 1
    return counts


def total(counts):
    return sum(counts.values())
