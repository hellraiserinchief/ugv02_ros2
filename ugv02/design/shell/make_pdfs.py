#!/usr/bin/env python3
"""Turn templates/*.svg into printable A4 PDFs at true 1:1 scale.

  ./make_pdfs.py                 → templates/pdf/templates.pdf (one file: index page + every sheet)
  ./make_pdfs.py --scale 50/49   → the same, enlarged to undo a printer that prints 2 % small
                                   (give "wanted/measured" from the 50 mm scale bar, or a factor)

Templates are numbered T01, T02… in the order of TEMPLATES in templates.scad.
Those that fit an A4 sheet are shelf-packed several to a sheet (rotated 90° where
that packs better), each labelled with its number; bigger ones are tiled.

Each template is placed at its real size (from the SVG's width/height in mm).
One that doesn't fit one A4 sheet (8 mm margins, either orientation) is tiled
over several sheets with a 15 mm overlap, crop marks and "tile r/c" labels:
trim along the dashed line and tape the sheets edge to edge.

Print the PDF with scaling set to "Actual size" / 100 % (never "Fit to page"),
then check the 50 mm scale bar on the sheet.

Uses headless Google Chrome (or $CHROME) to render the PDF.
"""
import glob
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "templates")
OUT = os.path.join(SRC, "pdf")
A4 = (210.0, 297.0)
MARGIN = 8.0
HEADER = 11.0       # mm reserved at the top of each sheet for the part-number header
OVERLAP = 15.0
INFO = {}           # name → (printed parts, what to check), read from TEMPLATE_INFO in templates.scad



def svg_size(path):
    head = open(path, encoding="utf-8", errors="replace").read(2000)
    w = re.search(r'width="([\d.]+)mm"', head)
    h = re.search(r'height="([\d.]+)mm"', head)
    if not (w and h):
        sys.exit(f"make_pdfs.py: {path} has no width/height in mm")
    return float(w.group(1)), float(h.group(1))


def template_info():
    """[(name, parts, check)] from TEMPLATE_INFO in templates.scad, in PDF order."""
    s = open(os.path.join(HERE, "templates.scad"), encoding="utf-8").read()
    m = re.search(r"^TEMPLATE_INFO = \[(.*?)\];", s, re.S | re.M)
    if not m:
        sys.exit("make_pdfs.py: TEMPLATE_INFO not found in templates.scad")
    return re.findall(r'\[\s*"([a-z_0-9]+)",\s*"([^"]*)",\s*"([^"]*)"\s*\]', m.group(1))


def layout(w, h):
    """Pick the orientation and tiling that needs the fewest sheets."""
    best = None
    for pw, ph in (A4, A4[::-1]):
        aw, ah = pw - 2 * MARGIN, ph - 2 * MARGIN - HEADER
        if w <= aw and h <= ah:
            nx = ny = 1
        else:
            nx = 1 if w <= aw else 1 + int((w - aw + (aw - OVERLAP) - 1e-9) // (aw - OVERLAP))
            ny = 1 if h <= ah else 1 + int((h - ah + (ah - OVERLAP) - 1e-9) // (ah - OVERLAP))
        cand = (nx * ny, pw, ph, nx, ny)
        if best is None or cand[0] < best[0]:
            best = cand
    return best[1:]


def pages_for(num, name, svg, w, h):
    pw, ph, nx, ny = layout(w, h)
    aw, ah = pw - 2 * MARGIN, ph - 2 * MARGIN - HEADER
    parts = INFO.get(name, ("", ""))[0]   # INFO is filled from templates.scad in main()
    stepx = aw - OVERLAP if nx > 1 else 0
    stepy = ah - OVERLAP if ny > 1 else 0
    pages = []
    for r in range(ny):
        for c in range(nx):
            x0 = c * stepx if nx > 1 else -(aw - w) / 2
            y0 = r * stepy if ny > 1 else -(ah - h) / 2
            k = r * nx + c + 1
            sheet = f"sheet {k}/{nx * ny}" if nx * ny > 1 else ""
            tile = f"tile row {r + 1}/{ny}, column {c + 1}/{nx}: overlap {OVERLAP:.0f} mm, trim along the dashed line" if nx * ny > 1 else ""
            marks = ""
            if nx * ny > 1:   # dashed trim lines where this sheet overlaps the next one
                if c < nx - 1:
                    marks += f'<div class="trim v" style="left:{aw - OVERLAP / 2}mm"></div>'
                if r < ny - 1:
                    marks += f'<div class="trim h" style="top:{ah - OVERLAP / 2}mm"></div>'
            pages.append((pw, ph, f'''
<section class="page" style="page:s{int(pw)}x{int(ph)};width:{pw}mm;height:{ph}mm">
  <div class="head" style="left:{MARGIN}mm;top:{MARGIN}mm;width:{aw}mm">
    <span class="num">{num}</span> <span class="name">{html.escape(name)}</span>
    <span class="parts">{html.escape(parts)}</span> <span class="sheet">{sheet}</span></div>
  <div class="area" style="left:{MARGIN}mm;top:{MARGIN + HEADER}mm;width:{aw}mm;height:{ah}mm">
    <img src="file://{html.escape(svg)}" style="left:{-x0}mm;top:{-y0}mm;width:{w}mm;height:{h}mm">
    {marks}
  </div>
  <div class="foot" style="left:{MARGIN}mm;top:{ph - MARGIN + 1.5}mm">{num} {html.escape(name)} · 1:1 · print at Actual size / 100 % · {html.escape(tile)}</div>
</section>'''))
    return pages


LABEL = 6.0   # mm above each packed template for its number / name
GAP = 5.0     # mm between packed templates


def fits_one_sheet(w, h):
    aw, ah = A4[0] - 2 * MARGIN, A4[1] - 2 * MARGIN - HEADER
    return (w <= aw and h + LABEL <= ah) or (h <= aw and w + LABEL <= ah)


def pack(items):
    """Shelf-pack (num, name, svg, w, h) items onto A4 portrait sheets, each at true size,
    rotated 90° when that fits better. Returns a list of sheets: [(x, y, rotated, item), ...]."""
    aw, ah = A4[0] - 2 * MARGIN, A4[1] - 2 * MARGIN - HEADER
    sheets = []          # each: {"shelves": [[y, height, x_used]], "items": [...], "y_used": float}
    for it in sorted(items, key=lambda i: -max(i[3], i[4])):
        w, h = it[3], it[4]
        placed = False
        for rot in (False, True):            # prefer upright, try rotated on existing shelves
            bw, bh = (h, w) if rot else (w, h)
            bh += LABEL
            if bw > aw:
                continue
            for sh in sheets:
                for shelf in sh["shelves"]:
                    if shelf[2] + bw <= aw and bh <= shelf[1]:
                        sh["items"].append((shelf[2], shelf[0], rot, it)); shelf[2] += bw + GAP
                        placed = True; break
                if placed:
                    break
                if sh["y_used"] + bh <= ah:   # a new shelf on this sheet
                    sh["shelves"].append([sh["y_used"], bh, bw + GAP])
                    sh["items"].append((0.0, sh["y_used"], rot, it)); sh["y_used"] += bh + GAP
                    placed = True; break
            if placed:
                break
        if not placed:   # new sheet; pick the rotation that leaves the most room
            rot = not (w <= aw and h + LABEL <= ah) or (h <= aw and w < h and w + LABEL <= ah)
            bw, bh = ((h, w) if rot else (w, h))
            sheets.append({"shelves": [[0.0, bh + LABEL, bw + GAP]], "items": [(0.0, 0.0, rot, it)],
                           "y_used": bh + LABEL + GAP})
    return [sh["items"] for sh in sheets]


def packed_page(k, n_total, placed):
    pw, ph = A4
    aw, ah = pw - 2 * MARGIN, ph - 2 * MARGIN - HEADER
    nums = ", ".join(f"{it[0]} {it[1]}" for _, _, _, it in sorted(placed, key=lambda p: p[3][0]))
    body = ""
    for x, y, rot, (num, name, svg, w, h) in placed:
        parts = INFO.get(name, ("", ""))[0]   # INFO is filled from templates.scad in main()
        bw, bh = (h, w) if rot else (w, h)
        body += f'''<div class="lbl" style="left:{x}mm;top:{y}mm;width:{max(bw, 60)}mm"><b>{num}</b> {html.escape(name)}
      <span>{html.escape(parts)}{" · rotated 90°" if rot else ""}</span></div>'''
        if rot:   # 90° clockwise about the top-left corner, shifted back into the box
            body += (f'<img src="file://{html.escape(svg)}" style="left:{x + h}mm;top:{y + LABEL}mm;'
                     f'width:{w}mm;height:{h}mm;transform-origin:0 0;transform:rotate(90deg)">')
        else:
            body += f'<img src="file://{html.escape(svg)}" style="left:{x}mm;top:{y + LABEL}mm;width:{w}mm;height:{h}mm">'
    return (pw, ph, f'''
<section class="page" style="page:s{int(pw)}x{int(ph)};width:{pw}mm;height:{ph}mm">
  <div class="head" style="left:{MARGIN}mm;top:{MARGIN}mm;width:{aw}mm">
    <span class="name">Templates</span> <span class="parts">{html.escape(nums)}</span>
    <span class="sheet">sheet {k}/{n_total}</span></div>
  <div class="area" style="left:{MARGIN}mm;top:{MARGIN + HEADER}mm;width:{aw}mm;height:{ah}mm">{body}</div>
  <div class="foot" style="left:{MARGIN}mm;top:{ph - MARGIN + 1.5}mm">1:1 · print at Actual size / 100 % · check each 50 mm scale bar</div>
</section>''')


SCALE = 1.0   # set by --scale: corrects a printer that prints slightly small or large


def parse_scale(argv):
    if "--scale" not in argv:
        return 1.0
    v = argv[argv.index("--scale") + 1]
    a, _, b = v.partition("/")
    f = float(a) / float(b) if b else float(a)
    if not 0.9 <= f <= 1.1:
        sys.exit(f"make_pdfs.py: --scale {v} = {f:.4f} is outside 0.9–1.1; check the measurement")
    return f


def render(pages, pdf_path, chrome, tmpdir):
    # one @page rule per size, applied through named pages
    sizes = sorted({(p[0], p[1]) for p in pages})
    css = "".join(f"@page s{int(w)}x{int(h)} {{ size: {w}mm {h}mm; margin: 0 }}\n" for w, h in sizes)
    body = "".join(p[2] for p in pages)
    doc = f'''<!doctype html><html><head><meta charset="utf-8"><style>
{css}
html, body {{ margin: 0; padding: 0; }}
.page {{ position: relative; overflow: hidden; break-after: page; }}
.page > * {{ transform: scale({SCALE}); transform-origin: 0 0; }}
.page:last-child {{ break-after: auto; }}
.area {{ position: absolute; overflow: hidden; }}
.area img {{ position: absolute; }}
.trim {{ position: absolute; border: 0 dashed #000; }}
.trim.v {{ top: 0; bottom: 0; border-left-width: 0.3mm; }}
.trim.h {{ left: 0; right: 0; border-top-width: 0.3mm; }}
.foot {{ position: absolute; font: 2.6mm sans-serif; color: #444; white-space: nowrap; }}
.head {{ position: absolute; height: {HEADER - 2}mm; border-bottom: 0.4mm solid #000; font: 3.2mm sans-serif;
        display: flex; align-items: baseline; gap: 3mm; white-space: nowrap; }}
.head .num {{ font: bold 7mm sans-serif; }}
.head .name {{ font: bold 4.5mm sans-serif; }}
.head .parts {{ color: #333; }}
.head .sheet {{ margin-left: auto; font-weight: bold; }}
.lbl {{ position: absolute; height: {LABEL}mm; font: 3mm sans-serif; white-space: nowrap; overflow: hidden; }}
.lbl b {{ font-size: 4.5mm; }}
.lbl span {{ color: #555; }}
.index {{ position: absolute; left: 15mm; top: 15mm; width: 180mm; font: 3.6mm sans-serif; }}
.index h1 {{ font-size: 7mm; margin: 0 0 3mm; }}
.index table {{ border-collapse: collapse; width: 100%; margin-top: 4mm; }}
.index td, .index th {{ border-bottom: 0.2mm solid #999; padding: 1.6mm 1.5mm; text-align: left; vertical-align: top; }}
.index td.n {{ font-weight: bold; font-size: 4.5mm; }}
</style></head><body>{body}</body></html>'''
    page_html = os.path.join(tmpdir, os.path.basename(pdf_path) + ".html")
    open(page_html, "w", encoding="utf-8").write(doc)
    r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", f"--print-to-pdf={pdf_path}", "file://" + page_html],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(pdf_path):
        sys.exit(f"make_pdfs.py: Chrome failed for {pdf_path}:\n{r.stderr[-800:]}")


def index_page(rows):
    trs = "".join(f'<tr><td class="n">{n}</td><td><b>{html.escape(name)}</b><br>{html.escape(parts)}</td>'
                  f'<td>{html.escape(check)}</td><td>{sheets}</td></tr>' for n, name, parts, check, sheets in rows)
    return (210.0, 297.0, f'''
<section class="page" style="page:s210x297;width:210mm;height:297mm">
  <div class="index">
    <h1>UGV02 shell: 1:1 check templates</h1>
    Print at <b>Actual size / 100 %</b> (never "Fit to page"). On each sheet, measure the 50 mm scale bar:
    it reads about 50.6 mm end to end (the end tick and outline included). Lay the real part on the template;
    holes and outlines are at true size. Multi-sheet templates overlap by {OVERLAP:.0f} mm: trim along the dashed
    line and tape edge to edge.
    <table><tr><th>No.</th><th>Template · printed parts</th><th>Check</th><th>Sheet</th></tr>{trs}</table>
  </div>
</section>''')


def main():
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        sys.exit("make_pdfs.py: needs google-chrome or chromium (or set $CHROME)")
    info = template_info()
    INFO.clear()
    INFO.update({n: (p, c) for n, p, c in info})
    missing = [n for n, _, _ in info if not os.path.isfile(os.path.join(SRC, n + ".svg"))]
    if missing:
        sys.exit(f"make_pdfs.py: templates/{missing[0]}.svg missing; run ./render.sh templates")
    names = [n for n, _, _ in info]
    if not names:
        sys.exit("make_pdfs.py: no templates/*.svg; run ./render.sh templates first")
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "*.pdf")):
        os.remove(old)                       # one PDF only: drop older per-template files
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        items = []
        for i, name in enumerate(names, 1):
            src = os.path.join(SRC, name + ".svg")
            num = f"T{i:02d}"
            w, h = svg_size(src)
            # OpenSCAD outlines every shape with a 0.5 mm stroke, which shrinks holes on paper:
            # thin it to 0.1 mm so hole sizes read true
            svg = os.path.join(tmp, name + ".svg")
            open(svg, "w", encoding="utf-8").write(
                re.sub(r'stroke-width="[\d.]+"', 'stroke-width="0.1"', open(src, encoding="utf-8").read()))
            items.append((num, name, svg, w, h))
        big = [it for it in items if not fits_one_sheet(it[3], it[4])]
        small = [it for it in items if fits_one_sheet(it[3], it[4])]
        packed = pack(small)
        tiled = [p for it in big for p in pages_for(*it)]
        n_total = len(packed) + len(tiled)
        allpages = [packed_page(k, n_total, pl) for k, pl in enumerate(packed, 1)] + tiled
        sheet_of = {}
        for k, pl in enumerate(packed, 1):
            for _, _, _, it in pl:
                sheet_of[it[0]] = str(k)
        for j, it in enumerate(big):
            first = len(packed) + 1 + sum(len(pages_for(*b)) for b in big[:j])
            sheet_of[it[0]] = f"{first}–{first + len(pages_for(*it)) - 1}"
        for num, name, _, w, h in items:
            parts, check = INFO.get(name, ("", ""))
            rows.append((num, name, parts, check, sheet_of[num]))
            print(f"{num} {name:12s} {w:5.0f} × {h:5.0f} mm → sheet {sheet_of[num]}")
        out = os.path.join(OUT, "templates.pdf")
        render([index_page(rows)] + allpages, out, chrome, tmp)
    print(f"\n{os.path.relpath(out, os.getcwd())}: index page + {len(allpages)} sheets.")
    if SCALE != 1.0:
        print(f"Scaled by {SCALE:.4f} to correct the printer.")
    print("Print at Actual size / 100 %, then check the 50 mm scale bar.")


if __name__ == "__main__":
    SCALE = parse_scale(sys.argv)
    main()
