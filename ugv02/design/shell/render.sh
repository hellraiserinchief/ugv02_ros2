#!/usr/bin/env bash
# Export every printable part (print-oriented STL), check bed fit, render PNG views.
#   ./render.sh            all parts + views
#   ./render.sh views      views only
#   ./render.sh panel_left one part
set -euo pipefail
cd "$(dirname "$0")"
OPENSCAD=${OPENSCAD:-openscad}
BED="175 155 165"   # 195 × 175 × 175 bed with a 1 cm margin (params.scad bed_use)
PARTS=$(python3 -I -c 'import re,sys; s=open(sys.argv[1]).read(); print(" ".join(re.findall(r"\"([a-z_]+)\"", re.search(r"^PARTS = \[(.*?)\];", s, re.S|re.M).group(1))))' ugv02_shell.scad)

views() {
  # Most views are solid (hex_lighten=false, also the default); assembled_iso_hex shows the
  # hex-lightened look (slow in CGAL).
  mkdir -p renders
  local common=(--imgsize=1600,1000 --colorscheme=Tomorrow --autocenter --viewall -D hex_lighten=false)
  "$OPENSCAD" -o renders/assembled_iso.png   "${common[@]}" --camera=0,0,0,62,0,35,0  ugv02_shell.scad
  "$OPENSCAD" -o renders/assembled_rear.png  "${common[@]}" --camera=0,0,0,62,0,215,0 ugv02_shell.scad
  "$OPENSCAD" -o renders/assembled_side.png  "${common[@]}" --camera=0,0,0,90,0,0,0 --projection=o ugv02_shell.scad
  "$OPENSCAD" -o renders/assembled_top.png   "${common[@]}" --camera=0,0,0,0,0,0,0 --projection=o -D show_scan=false ugv02_shell.scad
  "$OPENSCAD" -o renders/internals_iso.png   "${common[@]}" --camera=0,0,0,62,0,35,0 -D show_shell=false ugv02_shell.scad
  "$OPENSCAD" -o renders/exploded_iso.png    "${common[@]}" --camera=0,0,0,62,0,35,0 -D explode=1 -D show_scan=false ugv02_shell.scad
  "$OPENSCAD" -o renders/exploded_rear.png   "${common[@]}" --camera=0,0,0,62,0,215,0 -D explode=1 -D show_scan=false ugv02_shell.scad
  "$OPENSCAD" -o renders/assembled_iso_hex.png --imgsize=1600,1000 --colorscheme=Tomorrow --autocenter --viewall --camera=0,0,0,62,0,35,0 -D show_scan=false -D hex_lighten=true ugv02_shell.scad
}

options() {   # shell shape options: pictures only, no collision checks
  mkdir -p renders/options
  local c=(--imgsize=1400,900 --colorscheme=Tomorrow --autocenter --viewall)
  for s in ${STYLES:-current skirt wedge apc flare}; do
    "$OPENSCAD" -o "renders/options/${s}_iso.png"   "${c[@]}" --camera=0,0,0,62,0,35,0 -D "style=\"$s\"" options.scad
    "$OPENSCAD" -o "renders/options/${s}_side.png"  "${c[@]}" --camera=0,0,0,90,0,0,0 --projection=o -D "style=\"$s\"" options.scad
    "$OPENSCAD" -o "renders/options/${s}_front.png" "${c[@]}" --camera=0,0,0,90,0,90,0 --projection=o -D "style=\"$s\"" options.scad
  done
}

templates() {   # 1:1 paper templates (DXF + SVG) of key slices, see templates.scad
  mkdir -p templates
  local names
  names=$(python3 -I -c 'import re,sys; s=open(sys.argv[1]).read(); print(" ".join(re.findall(r"\[\s*\"([a-z_0-9]+)\",", re.search(r"^TEMPLATE_INFO = \[(.*?)\];", s, re.S|re.M).group(1))))' templates.scad)
  for t in $names; do
    "$OPENSCAD" -D "template=\"$t\"" -o "templates/$t.dxf" templates.scad
    "$OPENSCAD" -D "template=\"$t\"" -o "templates/$t.svg" templates.scad
  done
  python3 -I make_pdfs.py   # printable A4 PDFs at 1:1 (needs google-chrome)
}

part() {
  mkdir -p stl
  echo ">> $1"
  "$OPENSCAD" -D "part=\"$1\"" -o "stl/$1.stl" ugv02_shell.scad 2>&1 | grep -iE "warning|error" || true
}

case "${1:-all}" in
  views) views ;;
  options) options ;;
  templates) templates ;;
  all)   rm -f stl/*.stl   # no stale parts left behind from removed designs
         for p in $PARTS; do part "$p"; done
         python3 -I ../tools/stl_bbox.py $BED stl/*.stl
         views
         templates ;;   # paper templates + PDF, so they never lag the STLs
  *)     part "$1"; python3 -I ../tools/stl_bbox.py $BED "stl/$1.stl" ;;
esac
