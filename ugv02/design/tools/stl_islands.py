#!/usr/bin/env python3
"""List the connected pieces of an STL with their bounding boxes and rough volume.
Used on the collision-check output (vitamins ∩ printed parts).

usage: python3 -I stl_islands.py check.stl
"""
import sys


def main():
    tris = []
    cur = []
    for line in open(sys.argv[1], encoding="latin1"):
        t = line.split()
        if t and t[0] == "vertex":
            cur.append(tuple(round(float(x), 3) for x in t[1:4]))
            if len(cur) == 3:
                tris.append(cur); cur = []
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a

    for tr in tris:
        for v in tr[1:]:
            ra, rb = find(tr[0]), find(v)
            if ra != rb: parent[ra] = rb
    comps = {}
    for tr in tris:
        comps.setdefault(find(tr[0]), []).append(tr)
    out = []
    for c in comps.values():
        vs = [v for tr in c for v in tr]
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        vol = 0.0
        for a, b, cc in c:
            vol += (a[0]*(b[1]*cc[2]-b[2]*cc[1]) - a[1]*(b[0]*cc[2]-b[2]*cc[0]) + a[2]*(b[0]*cc[1]-b[1]*cc[0])) / 6
        out.append((abs(vol), mn, mx))
    for vol, mn, mx in sorted(out, key=lambda o: -o[0]):
        print("vol %8.1f mm3   X %7.1f..%7.1f  Y %7.1f..%7.1f  Z %7.1f..%7.1f" % (vol, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))


if __name__ == "__main__":
    main()
