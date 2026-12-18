#!/usr/bin/env python3
"""Print each STL's bounding box and fail if it won't fit the print bed.

usage: python3 -I stl_bbox.py BED_X BED_Y BED_Z file.stl...
A part may be rotated 90° about Z on the bed, so X/Y are compared after sorting.
"""
import struct
import sys


def bbox(path):
    data = open(path, "rb").read()
    mn, mx = [1e9] * 3, [-1e9] * 3
    if data[:5] == b"solid" and b"facet" in data[:400]:
        for line in data.decode("latin1").splitlines():
            t = line.split()
            if t and t[0] == "vertex":
                for i in range(3):
                    v = float(t[i + 1]); mn[i] = min(mn[i], v); mx[i] = max(mx[i], v)
    else:
        n = struct.unpack_from("<I", data, 80)[0]
        for k in range(n):
            v = struct.unpack_from("<12f", data, 84 + 50 * k)[3:]
            for j in range(9):
                mn[j % 3] = min(mn[j % 3], v[j]); mx[j % 3] = max(mx[j % 3], v[j])
    return mn, mx


def main():
    bed = [float(a) for a in sys.argv[1:4]]
    bad = 0
    for f in sys.argv[4:]:
        mn, mx = bbox(f)
        size = [mx[i] - mn[i] for i in range(3)]
        xy, bxy = sorted(size[:2]), sorted(bed[:2])
        ok = xy[0] <= bxy[0] and xy[1] <= bxy[1] and size[2] <= bed[2] and mn[2] > -0.01
        bad += not ok
        print("%-28s %6.1f x %6.1f x %6.1f  zmin=%6.2f  %s" % (
            f.split("/")[-1], size[0], size[1], size[2], mn[2], "ok" if ok else "DOES NOT FIT"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
