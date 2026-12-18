#!/usr/bin/env python3
"""Pull deck mounting features out of 'UGV02 DXF.dxf' (pure Python, no ezdxf).

The DXF is drawn 1:1. The top view of the deck is centred at DXF (660.80, 586.38):
the midpoints of the 252.45 / 243.18 / 214.04 dims, and of the two 203 rail lines.
The user confirmed that the switch/charger/antenna cluster (+X in DXF) is the
REAR, so rover coordinates (REP-103: +X forward, +Y left) are a 180° turn:
    X = -(x - 660.80),  Y = -(y - 586.38)

usage: python3 -I dxf_holes.py "UGV02 DXF.dxf" [--arcs]
"""
import sys

X0, Y0 = 660.80, 586.38
VIEW = (530.0, 440.0, 795.0, 735.0)  # top-view window in DXF units


def entities(path):
    lines = [l.strip() for l in open(path, encoding="latin1").read().split("\n")]
    cur, sec = None, None
    for c, v in zip(lines[0::2], lines[1::2]):
        if c == "0":
            if cur:
                yield cur
            cur = {"type": v, "sec": sec, "d": {}}
        elif cur is not None:
            if cur["type"] == "SECTION" and c == "2":
                sec = v
            cur["d"].setdefault(c, []).append(v)
    if cur:
        yield cur


def to_rover(x, y):
    return -(x - X0), -(y - Y0)


def main():
    path = sys.argv[1]
    want_arcs = "--arcs" in sys.argv
    out = []
    for e in entities(path):
        if e["sec"] != "ENTITIES" or e["type"] not in ("CIRCLE", "ARC"):
            continue
        if e["type"] == "ARC" and not want_arcs:
            continue
        x, y, r = (float(e["d"][k][0]) for k in ("10", "20", "40"))
        x = abs(x)  # some circles live in a mirrored block insert
        if not (VIEW[0] < x < VIEW[2] and VIEW[1] < y < VIEW[3]) or r > 15:
            continue
        X, Y = to_rover(x, y)
        extra = ""
        if e["type"] == "ARC":
            extra = " a=%s..%s" % (e["d"]["50"][0], e["d"]["51"][0])
        out.append((e["type"], round(2 * r, 2), round(X, 2), round(Y, 2), extra))
    for t in sorted(set(out), key=lambda t: (t[0], t[1], t[2], t[3])):
        print("%-6s D=%6.2f  X=%8.2f  Y=%8.2f%s" % t)


if __name__ == "__main__":
    main()
