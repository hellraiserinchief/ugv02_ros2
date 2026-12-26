#!/usr/bin/env bash
# Export every printable part (print-oriented STL), check bed fit, render PNG views.
#   ./render.sh            all parts + views
#   ./render.sh views      views only
#   ./render.sh assembly   assembly-step images (renders/assembly/, for assembly.md)
#   ./render.sh panel_lower_l   one part
set -euo pipefail
cd "$(dirname "$0")"
OPENSCAD=${OPENSCAD:-openscad}
BED="175 155 165"   # 195 × 175 × 175 bed with a 1 cm margin (params.scad bed_use)
BED_FULL="195 175 175"; FULL_BED_PARTS="floor_left floor_right"   # 193 long: test-fitted on the real bed without the margin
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


assembly() {   # one PNG per assembly step (assembly.scad, used by assembly.md)
  mkdir -p renders/assembly
  local n=1 tmp cam id
  tmp=$(mktemp -d)
  while :; do
    "$OPENSCAD" -o "$tmp/s.echo" -D "step=$n" -D 'mode="none"' assembly.scad 2>/dev/null || break
    grep -q "STEP=$n " "$tmp/s.echo" || break
    id=$(sed -n 's/.*ID=\([a-z0-9_]*\).*/\1/p' "$tmp/s.echo")
    cam=$(sed -n 's/.*CAM=\[\(.*\)\]".*/\1/p' "$tmp/s.echo" | tr -d ' ')
    [ -n "$id" ] || break
    echo ">> step $n $id"
    "$OPENSCAD" -o "renders/assembly/$(printf %02d "$n")_$id.png" --imgsize=1200,800 --colorscheme=Tomorrow \
      --autocenter --viewall --camera="$cam" -D "step=$n" assembly.scad 2>&1 | grep -iE "warning|error" || true
    n=$((n + 1))
  done
  rm -rf "$tmp"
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
  assembly) assembly ;;
  templates) templates ;;
  all)   rm -f stl/*.stl   # no stale parts left behind from removed designs
         for p in $PARTS; do part "$p"; done
         python3 -I ../tools/stl_bbox.py $BED $(ls stl/*.stl | grep -vE "/($(echo $FULL_BED_PARTS | tr ' ' '|'))\.stl$")
         python3 -I ../tools/stl_bbox.py $BED_FULL $(for f in $FULL_BED_PARTS; do echo stl/$f.stl; done)
         views
         templates ;;   # paper templates + PDF, so they never lag the STLs
  *)     part "$1"; b=$BED; [[ " $FULL_BED_PARTS " == *" $1 "* ]] && b=$BED_FULL
         python3 -I ../tools/stl_bbox.py $b "stl/$1.stl" ;;
esac
