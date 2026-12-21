#!/usr/bin/env python3
"""Slice the exported STLs (stl/) into G-code with SuperSlicer.

Writes gcodes/<printer>__<filament>__<print>/<part>.gcode plus summary.tsv, and
prints a print-time / filament table. gcodes/ is git-ignored.

  ./slice.py --printer 0.4mm-nozzle-UBL --filament PLA-1.75-0.95 --print iTopie-3mm-default-fast
  ./slice.py ... --parts panel_lower_l rear_tower    # only these parts
  ./slice.py ... --supports                          # auto supports (only the nose caps need them)
  ./slice.py ... --kinect                            # include the Kinect variants and bracket
  ./slice.py --list                                  # show the available profiles

It fails before slicing if the profiles don't exist or don't match:
  - the printer isn't FFF;
  - a print or filament profile's compatible_printers / compatible_prints list
    excludes the chosen printer / print;
  - a part is larger than the printer's bed or max print height.
It warns about what it can't check (inherited presets, *_condition expressions).

SuperSlicer 2.7.61.8's command line segfaults on `wipe_tower_extruder = 0`, so
the profiles are loaded from temporary copies without that line (only when the
wipe tower is off). Your own profiles are never modified. It also segfaults when
several copies are sliced with supports, so with --supports a part with qty > 1
is sliced once as <part>__print_x<N>.gcode (print it N times) and its time and
filament are multiplied by N.
"""
import argparse
import concurrent.futures as cf
import glob
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
OUT_ROOT = os.path.join(HERE, "gcodes")
SCAD = os.path.join(HERE, "ugv02_shell.scad")
DEFAULT_CFG = os.path.expanduser("~/.config/SuperSlicer")
KINECT_ONLY = ("kinect",)            # parts with this in their name need --kinect


def die(msg):
    sys.exit("slice.py: error: " + msg)


def warn(msg):
    print("slice.py: warning: " + msg, file=sys.stderr)


# ---------------------------------------------------------------- profiles
def read_ini(path):
    cfg = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip()
    return cfg


def resolve_profile(kind, name, cfg_dir):
    if os.path.isfile(name):
        return os.path.abspath(name)
    path = os.path.join(cfg_dir, kind, name + ".ini")
    if os.path.isfile(path):
        return path
    avail = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(cfg_dir, kind, "*.ini")))
    die(f"{kind} profile '{name}' not found in {os.path.join(cfg_dir, kind)}.\n"
        f"  available {kind} profiles: {', '.join(avail) or '(none)'}")


def name_list(v):
    # SuperSlicer stores lists as  "name one";"name two"  or a bare name
    v = v.strip()
    if not v:
        return []
    return [x.strip().strip('"') for x in v.split(";") if x.strip().strip('"')]


def check_profiles(printer, filament, prt, names):
    pr, fi, pt = (read_ini(p) for p in (printer, filament, prt))
    errors = []
    if pr.get("printer_technology", "FFF") != "FFF":
        errors.append(f"printer '{names[0]}' is {pr.get('printer_technology')}, not FFF")
    for label, cfg in (("print", pt), ("filament", fi)):
        allowed = name_list(cfg.get("compatible_printers", ""))
        if allowed and names[0] not in allowed:
            errors.append(f"{label} profile '{names[2] if label == 'print' else names[1]}' is only compatible "
                          f"with printers {allowed}, not '{names[0]}'")
        if cfg.get("compatible_printers_condition"):
            warn(f"{label} profile has compatible_printers_condition = {cfg['compatible_printers_condition']} "
                 "(not evaluated here; check it in the GUI)")
    allowed_prints = name_list(fi.get("compatible_prints", ""))
    if allowed_prints and names[2] not in allowed_prints:
        errors.append(f"filament '{names[1]}' is only compatible with prints {allowed_prints}, not '{names[2]}'")
    if fi.get("compatible_prints_condition"):
        warn(f"filament compatible_prints_condition = {fi['compatible_prints_condition']} (not evaluated here)")
    for label, cfg, n in (("printer", pr, names[0]), ("filament", fi, names[1]), ("print", pt, names[2])):
        if cfg.get("inherits"):
            warn(f"{label} profile '{n}' inherits '{cfg['inherits']}'; the command line only sees "
                 "the values saved in this file")
    if errors:
        die("profiles don't match:\n  - " + "\n  - ".join(errors))
    return pr, fi, pt


def bed_size(pr):
    pts = [tuple(float(c) for c in p.split("x")) for p in pr.get("bed_shape", "0x0,200x0,200x200,0x200").split(",")]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys), float(pr.get("max_print_height", "200") or 200)


def patched_copy(path, tmpdir):
    cfg = read_ini(path)
    text = open(path, encoding="utf-8", errors="replace").read()
    if cfg.get("wipe_tower_extruder") == "0" and cfg.get("wipe_tower", "0") in ("0", "false"):
        text = re.sub(r"^wipe_tower_extruder = 0\s*$", "", text, flags=re.M)
    out = os.path.join(tmpdir, os.path.basename(os.path.dirname(path)) + "__" + os.path.basename(path))
    open(out, "w", encoding="utf-8").write(text)
    return out


# ---------------------------------------------------------------- parts
def stl_bbox(path):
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
    return [mx[i] - mn[i] for i in range(3)]


def part_list():
    """The printable parts named in PARTS in ugv02_shell.scad (stray STLs in stl/ are ignored)."""
    m = re.search(r"^PARTS = \[(.*?)\];", open(SCAD).read(), re.S | re.M)
    return re.findall(r'"([a-z_0-9]+)"', m.group(1)) if m else []


def quantities():
    m = re.search(r"^QTY = \[(.*?)\];", open(SCAD).read(), re.S | re.M)
    return {k: int(v) for k, v in re.findall(r'\["([a-z_]+)",\s*(\d+)\]', m.group(1))} if m else {}


def secs(t):
    return sum(int(v) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for v, u in re.findall(r"(\d+)\s*([dhms])", t))


def fmt(s):
    return "%dh %02dm" % (s // 3600, (s % 3600) // 60)


def find_slicer(arg):
    for c in [arg, os.environ.get("SUPERSLICER")] + sorted(glob.glob(os.path.expanduser("~/appimages/SuperSlicer*.AppImage"))):
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    die("SuperSlicer not found: pass --slicer PATH or set $SUPERSLICER")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--printer"); ap.add_argument("--filament"); ap.add_argument("--print", dest="prt")
    ap.add_argument("--parts", nargs="*", help="part names (default: every STL in stl/)")
    ap.add_argument("--kinect", action="store_true", help="include the Kinect-only parts")
    ap.add_argument("--supports", action="store_true", help="enable automatic support material")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--config-dir", default=DEFAULT_CFG, help="SuperSlicer config dir (default %(default)s)")
    ap.add_argument("--slicer", help="SuperSlicer executable / AppImage")
    ap.add_argument("--list", action="store_true", help="list the available profiles and exit")
    a = ap.parse_args()

    if a.list:
        for kind in ("printer", "filament", "print"):
            names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(a.config_dir, kind, "*.ini")))
            print(f"{kind}: " + ", ".join(names))
        return
    if not (a.printer and a.filament and a.prt):
        ap.error("--printer, --filament and --print are required (use --list to see them)")

    names = [a.printer, a.filament, a.prt]
    printer = resolve_profile("printer", a.printer, a.config_dir)
    filament = resolve_profile("filament", a.filament, a.config_dir)
    prt = resolve_profile("print", a.prt, a.config_dir)
    names = [os.path.basename(p)[:-4] if p.endswith(".ini") else n for p, n in zip((printer, filament, prt), names)]
    pr, fi, _ = check_profiles(printer, filament, prt, names)
    slicer = find_slicer(a.slicer)

    # parts
    stls = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(STL_DIR, "*.stl"))}
    if not stls:
        die(f"no STLs in {STL_DIR}; run ./render.sh first")
    if a.parts:
        missing = [p for p in a.parts if p not in stls]
        if missing:
            die(f"unknown parts {missing}; available: {', '.join(sorted(stls))}")
        parts = a.parts
    else:
        known = set(part_list())
        stray = sorted(p for p in stls if p not in known)
        if stray:
            warn(f"ignoring STLs that aren't in PARTS (stale?): {', '.join(stray)}")
        parts = sorted(p for p in stls if p in known and (a.kinect or not any(k in p for k in KINECT_ONLY)))
    bx, by, bz = bed_size(pr)
    too_big = []
    for p in parts:
        sx, sy, sz = stl_bbox(stls[p])
        fits = (sx <= bx and sy <= by) or (sy <= bx and sx <= by)
        if not fits or sz > bz:
            too_big.append(f"{p} {sx:.0f}×{sy:.0f}×{sz:.0f} > bed {bx:.0f}×{by:.0f}×{bz:.0f}")
    if too_big:
        die("parts don't fit printer '%s':\n  - %s" % (names[0], "\n  - ".join(too_big)))
    qty = quantities()

    out_dir = os.path.join(OUT_ROOT, "__".join(names))
    os.makedirs(out_dir, exist_ok=True)
    cx, cy = bx / 2, by / 2
    with tempfile.TemporaryDirectory() as tmp:
        loads = [patched_copy(p, tmp) for p in (printer, filament, prt)]

        def job(part):
            gc = os.path.join(out_dir, part + ".gcode")
            cmd = [slicer, "--export-gcode"]
            for l in loads:
                cmd += ["--load", l]
            if a.supports:
                cmd += ["--support-material", "--support-material-auto"]
            q = qty.get(part, 1)
            # SuperSlicer 2.7.61.8 segfaults on several copies + supports (--duplicate or --merge),
            # so with supports one copy is sliced and its time/filament are multiplied by qty.
            per_copy = a.supports and q > 1
            if q > 1 and not per_copy:
                cmd += ["--duplicate", str(q)]
            cmd += ["--center", f"{cx},{cy}", "-o", gc, stls[part]]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0 or not os.path.isfile(gc):
                if os.path.isfile(gc):
                    os.remove(gc)   # a crash can leave a partial file behind
                return part, q, None, None, (r.stdout + r.stderr)[-600:]
            tail = open(gc, errors="ignore").read()[-30000:]
            t = re.search(r"^; estimated printing time \(normal mode\) = (.+)$", tail, re.M)
            mm = re.search(r"^; filament used \[mm\] = ([\d.]+)", tail, re.M)
            k = q if per_copy else 1
            if per_copy:
                os.replace(gc, os.path.join(out_dir, f"{part}__print_x{q}.gcode"))
            return part, q, (secs(t.group(1)) * k) if t else None, (float(mm.group(1)) * k) if mm else 0.0, None

        with cf.ThreadPoolExecutor(a.jobs) as ex:
            results = sorted(ex.map(job, parts))

    failed = [(p, err) for p, _, _, _, err in results if err]
    dia = float(fi.get("filament_diameter", "1.75").split(",")[0])
    dens = float(fi.get("filament_density", "0").split(",")[0] or 0) or 1.24
    area = 3.14159265 * dia * dia / 4
    tot_t = tot_mm = 0
    lines = ["part\tqty\ttime\tfilament_m\tgcode"]
    print(f"\n{names[2]}  ·  {names[1]}  ·  {names[0]}{'  ·  supports' if a.supports else ''}")
    print("%-24s %4s %10s %10s" % ("part", "qty", "time", "filament"))
    for p, q, s, mm, err in results:
        if err:
            print("%-24s %4d %10s" % (p, q, "FAILED"))
            continue
        tot_t += s or 0; tot_mm += mm
        print("%-24s %4d %10s %9.1fm" % (p, q, fmt(s or 0), mm / 1000))
        name = f"{p}__print_x{q}.gcode" if (a.supports and q > 1) else f"{p}.gcode"
        lines.append(f"{p}\t{q}\t{fmt(s or 0)}\t{mm / 1000:.2f}\t{name}")
    grams = tot_mm * area * dens / 1000
    print("%-24s %4s %10s %9.1fm  (≈ %.0f g at %.2f g/cm³)" % ("TOTAL", "", fmt(tot_t), tot_mm / 1000, grams, dens))
    lines.append(f"TOTAL\t\t{fmt(tot_t)}\t{tot_mm / 1000:.2f}\t≈{grams:.0f} g")
    open(os.path.join(out_dir, "summary.tsv"), "w").write("\n".join(lines) + "\n")
    print(f"\nG-code in {os.path.relpath(out_dir, os.getcwd())}/")
    if failed:
        for p, err in failed:
            print(f"\n--- {p} failed ---\n{err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
