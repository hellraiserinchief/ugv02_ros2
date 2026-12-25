# UGV02 shell: chamfered-box printed body and hardware mounts

This is an OpenSCAD model of everything that sits on the UGV02 deck. It has two layers:

- **Bolted structure:** the floor, the TX2 towers, the rear tower (lidar mast) with its screwed-on I/O plate, the battery hoops (which also carry the SSD), the speaker pods, the fan bracket, the lidar hat and the Kinect bracket.
- **A printed frame with flat panels:** the body is a chamfered box. Each side has a near-vertical wall (tucked in 3° at the floor, so the rail bolts sit outside the skin), a 45° chamfer, a gently sloped lid shoulder and a flat lid; the nose and tail are flat vertical faces, and every edge round them is chamfered 45°. Between X −100 and 68 the cross-section is constant, so that stretch is flat 2.4 mm panels on a frame (two formers, two longerons, a top plate = the lid). The nose and tail are caps, two halves each.
- **Character:** the nose face has a recessed dark **visor** (camera aperture, fan grille on the right, matching grille on the left) and a **status light bar** as the mouth. The lidar sits on a short **hat** on the lid, and the ReSpeaker sits flat in front of it. Ø10 × 2 mm magnet pairs (12 pairs, 24 magnets) hold the removable panels.

All printed parts are PETG. Each fits a 195 × 175 × 175 bed **with a 1 cm margin on every side** (175 × 155 × 165), and `render.sh` enforces that. The one exception is the two floor halves (193 × 114), which use the full bed.

Two switches in `params.scad` (or `-D name=value`):
- `hex_lighten = false` (default): solid parts. Set it to `true` for hex holes through the floor plates and the nose/tail caps (`hex_af` 12 mm across flats, `hex_web` 3 mm, `hex_border` 7 mm solid around edges, seams, magnets, hooks, screws and cut-outs). It's off by default because, with 3 mm walls, the extra perimeters around every hole make prints *slower* (see Slicing); it saves only about 5% filament.
- `with_kinect = false`: the first print has no Kinect. Set it to `true` once the Kinect lite exists, then print `panel_front_l_kinect`, `panel_front_r_kinect` and `kinect_bracket`. Those are the only differences, plus two nut traps in the front frame that are always there.

![assembled](renders/assembled_iso.png)
![exploded](renders/exploded_iso.png)

Other views are in `renders/`: `assembled_rear`, `assembled_side`, `assembled_top`, `internals_iso` (shell hidden, cable runs shown) and `exploded_rear`.

## Files

| Path | What it is |
|---|---|
| `ugv02_shell.scad` | Top level. `part="assembly"` (default) or a part name; `explode=0..1`; `show_shell`, `show_vitamins`, `show_cables`, `show_scan`; `check` / `check_parts` collision modes |
| `params.scad` | All shared dimensions: bed, PETG fits, magnets, fasteners, DXF deck features, the box outline (profile, faces, chamfers), cap seams |
| `lib/facets.scad` | The shell body as an intersection of facet half-spaces. Insetting every plane gives an exact uniform skin. `shell_section()` gives exact 2D footprints |
| `lib/panels.scad` | Cap regions (nose and tail halves) and seam ribs |
| `parts/frame.scad` | The frame (formers, longerons, top plate) and the flat panels, built from the exact 2D cross-section with mitred edges |
| `lib/fasteners.scad`, `lib/magnets.scad` | Hole, nut-trap and magnet-pocket cutters |
| `parts/structure.scad` | Bolted parts and the internal layout (battery, hub, SSD, buck, speakers, fan, E-stop, rear I/O) |
| `parts/panels.scad` | The panels, with the camera window, ReSpeaker mount, fan grille, speaker grilles, vents, E-stop hole and bulkhead window |
| `vitamins/` | Bought-in parts at real dimensions (see sources below), including the Kinect placeholder, and the cable runs |
| `lib/body.scad` | Builds the chamfered box's planes from the profile, face and chamfer values in `params.scad` |
| `frames.yaml` | Sensor poses for the URDF (`laser_frame`, `camera_link`, `kinect_link`, `respeaker_link`, speakers, `imu_link`). **A symlink** to `src/ugv02_bringup/urdf/frames.yaml`, which the robot's URDF is generated from at launch. Edit it in place; an editor that replaces the file must keep the link |
| `render.sh` | Exports every print-oriented STL to `stl/` (gitignored), checks bed fit, renders `renders/*.png` |
| `slice.py` | Slices `stl/` into `gcodes/` (gitignored) with SuperSlicer, checking the profiles match |
| `templates.scad`, `make_pdfs.py` | 1:1 paper templates (DXF/SVG, plus one numbered A4 PDF) of key slices for checking sizes |
| `../tools/` | Pure-Python helpers: `dxf_holes.py` (deck features from the DXF), `stl_bbox.py` (bed check), `stl_islands.py` (lists collision pieces) |

## Commands

### OpenSCAD: view

```bash
cd ~/code/ros2/ugv02_ros2/ugv02/design/shell
openscad ugv02_shell.scad                                   # full assembly (GUI; Window → Customizer for the switches)
openscad -D show_shell=false ugv02_shell.scad               # interior only, with cable runs
openscad -D explode=1 -D show_scan=false ugv02_shell.scad   # exploded
openscad -D with_kinect=true ugv02_shell.scad               # with the Kinect lite + its bracket
openscad -D hex_lighten=true ugv02_shell.scad               # hex-lightened look (slow: ~3–4 min per panel)
openscad -D 'part="panel_lower_l"' ugv02_shell.scad          # one part, as it sits on the bed
```

### OpenSCAD: export

```bash
./render.sh                  # every STL into stl/, bed check (175 × 155 × 165; floor halves 195 × 175), PNG views into renders/
./render.sh panel_lower_l     # one part + its bed check
./render.sh views            # PNG views only

# one part with overrides, without editing params.scad
openscad -D 'part="panel_lower_l"' -o stl/panel_lower_l.stl ugv02_shell.scad
openscad -D hex_lighten=true -D hex_af=20 -D hex_web=4 -D 'part="panel_front_l"' -o stl/panel_front_l.stl ugv02_shell.scad
openscad -D with_kinect=true -D 'part="panel_front_l_kinect"' -o stl/panel_front_l_kinect.stl ugv02_shell.scad
python3 -I ../tools/stl_bbox.py 175 155 165 stl/*.stl    # bed check on any STLs
```

`render.sh` uses whatever is in `params.scad`; the `part` names are listed in `PARTS` in `ugv02_shell.scad`.

### Paper templates (1:1 DXF/SVG)

```bash
./render.sh templates      # templates/<name>.dxf + .svg, and templates/pdf/templates.pdf (all git-ignored)
./make_pdfs.py             # just the PDF again, from the existing SVGs
```

**To print:** open `templates/pdf/templates.pdf` in a PDF viewer (Evince is installed). It's one file: an index page (template number T01–T10, the printed parts it checks, which sheet it's on), then the sheets. Templates are packed several to an A4 sheet at true size, some rotated 90°, each labelled with its number. Print with scaling set to **"Actual size" / 100 %**, never "Fit to page", and measure the 50 mm bar on the sheet. It reads about 50.6 mm end to end: 50 mm plus the 0.5 mm end tick and the thin outline. If it still reads short or long at 100 % (some printers print 1–2 % small, and a Letter/A4 paper mismatch does it too), regenerate with a correction from your measurement: `./make_pdfs.py --scale 50/49` (wanted/measured, or a plain factor like `1.02`). Then print at 100 % again and check the bar. Templates bigger than A4 are tiled over several sheets with a 15 mm overlap: cut along the dashed line and tape them edge to edge. `make_pdfs.py` uses headless Chrome.

Slices through the real part geometry, to print at **100 % (actual size, no "fit to page")** and lay the hardware on. Each has a 50 mm scale bar, so measure it first. Reference shapes (board outlines, the lidar head circle, SSD screw marks) show as thin lines or cut lines.

| Template | Check |
|---|---|
| `deck` | lay on the UGV02 deck: outline, every hole, the side-rail lines |
| `floor_left`, `floor_right` | floor plates: rail bolts, deck feet, pass-holes, driver-board access hole |
| `tx2_towers` | lay the TX2 carrier on the outline: its 4 holes should sit on the towers |
| `ssd_hoops` | lay the SSD on the outline: its 4 bottom holes should hit the crosses |
| `lidar_hat` | lay the A1 on it, head on the circle: its 4 holes and the plug slot should line up |
| `respeaker` | the board's outline and 3 holes, and the cover footprint |
| `speaker` | the driver's cut-out and 44.5 mm screw square, and the back-cup flange |
| `fan` | the 40 mm fan's holes (32 mm apart) |
| `bulkhead` | the rear I/O plate seen from behind: switch, DC port, button, OLEDs, antennas |

The DXFs open in LibreCAD/Inkscape and the SVGs print from a browser (set the scale to 100 %).

### OpenSCAD: collision checks

Each check should report `Volumes: 1` (nothing but the empty outer volume). The hex holes only remove material, so run the checks with `hex_lighten=false` (fast).

```bash
openscad -D check=true -D show_scan=false -D with_kinect=true -o /tmp/c1.stl ugv02_shell.scad   # components vs printed parts
openscad -D check_parts=true -D with_kinect=true -o /tmp/c2.stl ugv02_shell.scad                # panels vs structure
python3 -I ../tools/stl_islands.py /tmp/c1.stl                                                   # where any overlaps are
```

### SuperSlicer: G-code (`slice.py`)

```bash
./slice.py --list                                   # available printer / filament / print profiles
./slice.py --printer 0.4mm-nozzle-UBL --filament PLA-1.75-0.95 --print iTopie-3mm-default-fast
./slice.py ... --parts panel_lower_l rear_tower      # only some parts
./slice.py ... --supports                           # automatic supports (only the nose caps need them)
./slice.py ... --kinect                             # include the Kinect variants and bracket
```

It writes `gcodes/<printer>__<filament>__<print>/<part>.gcode` plus `summary.tsv` (git-ignored). With `--supports`, a part needed more than once is sliced as one copy, `<part>__print_x<N>.gcode`, to print N times, because SuperSlicer 2.7.61.8 segfaults when several copies are sliced with supports, applies the `QTY` multiples, and prints a time/filament table. It **stops with an error** if a profile doesn't exist, if the profiles don't match (non-FFF printer, `compatible_printers` / `compatible_prints` exclusions), or if a part is bigger than the printer's bed. It works around the `wipe_tower_extruder = 0` crash with temporary profile copies.

### SuperSlicer: print-time estimates (manual)

SuperSlicer 2.7.61.8 (`~/appimages/SuperSlicer-ubuntu_22.04-2.7.61.8.AppImage`) **segfaults on the command line** with the iTopie print profiles, because of the line `wipe_tower_extruder = 0` (the GUI is fine). Slice with a copy that drops that line; the wipe tower is off anyway, so times are unaffected:

```bash
SS=~/appimages/SuperSlicer-ubuntu_22.04-2.7.61.8.AppImage
CFG=~/.config/SuperSlicer
for p in iTopie-3mm-default iTopie-3mm-default-fast iTopie-3mm-default-fast-prototype; do
  grep -v '^wipe_tower_extruder = 0$' $CFG/print/$p.ini > /tmp/$p.ini
done

# one part (profiles load in order printer → filament → print; later ones override)
$SS --export-gcode \
  --load $CFG/printer/0.4mm-nozzle-UBL.ini \
  --load $CFG/filament/PLA-1.75-0.95.ini \
  --load /tmp/iTopie-3mm-default-fast.ini \
  --center 97.5,87.5 -o /tmp/panel_lower_l.gcode stl/panel_lower_l.stl
grep -E '^; estimated printing time|^; filament used \[mm\]' /tmp/panel_lower_l.gcode

# several parts on one plate: list them and add --merge; include supports in the estimate:
$SS --export-gcode --load $CFG/printer/0.4mm-nozzle-UBL.ini --load $CFG/filament/PLA-1.75-0.95.ini \
  --load /tmp/iTopie-3mm-default-fast.ini --merge --support-material --support-material-auto \
  -o /tmp/small_parts.gcode stl/deck_spacer.stl stl/battery_hoop.stl
```

The PLA profile has no density, so SuperSlicer reports 0 g. Weight ≈ length (mm) × 2.405 mm² × 1.24 g/cm³ ÷ 1000.

**Chamfered box, no supports, in the print orientations above** (`slice.py` default, no Kinect): `default` **37 h 26 m** (≈ 715 g), `-fast` **29 h 11 m** (≈ 715 g), `-fast-prototype` **25 h 30 m** (≈ 582 g). The per-part table below is from the angular design; the box's top plate (the whole lid) takes 2 h 01 m on `-fast`, the nose caps 1 h 48 m / 1 h 44 m, the tail caps 53 m / 44 m and the lidar hat 57 m.

The shell itself (frame, flat panels and caps) is about 13 h 45 m on `-fast`, against about 14 h 50 m for the previous 8 big panels. The removable side panels take 3 h 47 m in all, vs 7 h 45 m before. Per part on `-fast`:

| Part | Time | Part | Time |
|---|---|---|---|
| `panel_front_l` / `_r` (nose caps) | 1 h 44 m / 1 h 38 m | `top_plate` | 1 h 08 m |
| `panel_lower_l` / `_r` | 1 h 13 m / 1 h 12 m | `longeron_l` / `_r` | 58 m each |
| `panel_rear_l` / `_r` (tail caps) | 1 h 01 m / 54 m | `panel_upper_l` / `_r` | 41 m each |
| `former_front_l` / `_r` | 27 m / 28 m | `former_rear_l` / `_r` | 18 m each |
| `tpu_strips` (TPU) | 7 m | | |

The nose caps still need supports touching the build plate only, for the undercut; the rear caps need a brim.

## Layout

**Coordinates (deck frame, mm):**
- **Origin:** the centre of the UGV02 top plate, on its top surface. That's the middle of the 252.45 mm overall length and halfway between the side rails, which are 203 mm apart. The plate top is about 84 mm above the ground.
- **Axes:** +X forward, +Y the rover's left, +Z up (REP-103).
- **Rear:** the end of the deck with the switch, charger, antenna and screen.
- **TX2 points:** these use NVIDIA's board coordinates (origin at a board corner, X along the button/J21 edge, I/O edge at Y = 170.18), converted with `tx2_to_deck()`.

| Level (z) | What sits there |
|---|---|
| 0 | UGV02 deck plate. The 20 × 10 side rails sit at Y ±101.5, X ±72 |
| 0–10 | **Raceway**: the gap under the floor, used for cables. Pass-holes at the rear (X −108…−86.5, Y ±28: behind the battery, against the deck's display cut-out), nose-left (14 × 12), left (16 × 14) and right-rear (18 × 16), big enough to feed USB-A, barrel and JST plugs through |
| 10–14 | **Floor**: four pieces (left/right × rear/front of X −12), bolted to the rail slots with M3 drop-in T-nuts and joined by straps underneath (one along Y = 0, one across each X −12 joint). Hex-lightened when `hex_lighten` is on. **Front frame** under the nose |
| 10–14 | **Driver-board access hole** in the floor (X 33…70, Y ±30). It sits over the deck cut-out where the ESP32 board's two USB-C ports (ESP32 and LIDAR) face forward. Cables drop into the raceway here; lift the battery (2 hoops, 4 screws) to reach the board |
| 14–59 | LiFePO4 155 × 75 × 45, lying flat, left of centre (X −85…70, Y −15…60) |
| 14–42 | USB-HUB-4U flat on the right floor (X −22…65, Y −75…−27). The four A ports face the right wall with about 10 mm to spare, and the input faces the battery with about 13 mm: every plug here is a DIY 90° plug (see below). Turning the hub doesn't help: with its ports facing fore/aft it needs 86 mm across, and there are only about 75 mm between the battery and the wall. The PAM8403 amp sits on the hub's lid |
| 14–76 | Speaker pods on the side walls (left X −10, right X −45 behind the hub). Buck converter on the front frame in the nose |
| 42–76 | **Kinect lite** bar across the nose as a chin (X 100…140, ±115 wide), on a bolted bracket off the front frame. With it fitted, the Kinect bar takes the mouth's place and the light bar is left out |
| 60–66 | **Status light bar** (mouth) across the face, Y ±45: a clear/natural PETG diffuser (`light_bar`) glued into the slot, holding a 10 mm WS2812B strip |
| 62.5–69.5 | 2.5" SSD flat on the two battery-hoop bridges |
| 72 | **Jetson TX2 carrier PCB** on 4 printed towers at its mini-ITX holes. It isn't rotated: the camera (E3326, flat on J22, sensor beside J26) looks forward at z 88.6, and the I/O edge (DC jack at the front-left corner, USB3, antennas) faces the rover's **left**. The board is shifted 8 mm right, so the DIY 90° plugs on its left edge have about 20 mm to the inside of the left wall (the rear-left tower against the battery's corner stops it going further). Its right edge runs under a notch in the front cap's seam rib |
| 14–100 | Side walls, ±96 at the floor leaning out to ±101 (the rail T-nut bolts at ±101.5 stay outside the skin): room for the 90° plugs on the TX2's left edge. The flat nose face is at X 116, the flat tail face at X −118; the four vertical corners are chamfered 18 mm |
| 80–104 | **Visor**, recessed 4 mm into the nose face with 45° walls (Y ±66): camera aperture (lens at z 88.6), fan grille on the right, matching grille on the left |
| 100–116 | 45° chamfer (the longerons) |
| 116–126 | Lid shoulder, sloped about 17° (the upper panels), up to the flat lid (Y ±52) |
| 126 | **Lid** (the top plate, 7.4 mm over the TX2 heatsink). The **ReSpeaker** lies flat on it in front of the hat, on a 3 mm printed ring (`respeaker_mount`) under its grille cover. The 3 M2 screws clamp cover, board, ring and lid (nuts underneath). Its plug edge faces right (−Y); 90° plugs drop through a slot in the lid, ahead of the heatsink. Cover top ≈ z 141.5 |
| 126–136 | **Lidar hat**: a low turret on the rear of the lid, bolted through it (4 M3, nuts underneath). The lidar sits on its 4 bosses; its plug sits inside the turret and the wires go down through a slot. The tail overhangs the rear face by about 32 mm, like a cap's brim. **Lid, hat, lidar and ReSpeaker lift off as one unit** (4 countersunk screws, two of them beside the hat) |
| 173 | RPLidar scan plane, clear of everything (ReSpeaker cover 141.5, antenna tips ≈ 145). Lidar top ≈ 186 |

**Rear wall (I/O plate, flush with the skin), seen from behind.** The plate (`io_plate`) is a separate flat part held to four pads on the rear tower by 4 countersunk M3 × 10 into captive nuts, so a new port only means reprinting the plate (about 40 min), not the tower. The plate is 132 × 62 mm (Y ±66). Its screws sit at Y ±31, Z 19.5 and Y ±59, Z 68, clear of every port; the tower's webs run diagonally out to the plate's edges so the two OLED boards have the middle to themselves. Edit `io_items` and reprint. From the rover's left (+Y) to its right (−Y):

| Row | Left (+Y) ← → Right (−Y) |
|---|---|
| Top | TX2 1.3" OLED (left) |
| Middle | rover 0.91" OLED (right) · rover SMA antenna (far right) |
| Bottom | TX2 RP-SMA (far left) · rover power switch · DC charge port · TX2 power button (12 mm) · TX2 RP-SMA (far right) |

The antennas sit low so the whips, swivelled up and 15° outboard, stay below the lidar scan plane and clear the hat's brim. The 22 mm E-stop is not on the rear: it sits **on top of the nose**, head up (X 85, Y +34), so you can slap it from the front, either side or above. Its bushing goes through the left nose cap's top and a shelf cantilevered off the front former, so a slap loads the frame, not the cap. The head tops out at about Z 156, below the lidar scan plane.

### What is bolted and what is magnetic

- **Bolted** (M3 with captive hex nuts, no heat-set inserts): everything that carries load or sets a sensor's pose. That covers the floor, the TX2 towers, the rear tower with the mast, the E-stop shelf on the front former, the lidar hat (through the lid), the Kinect bracket, the hoops, the pods and the fan bracket. A spinning lidar on magnets would creep and quietly ruin SLAM.
- **The frame** (`parts/frame.scad`), bolted:
  - **Front and rear formers:** flat 4 mm rings, 8 mm deep inside the skin, in two halves each. Each half has one foot screwed into the floor, and an L seat under the panel ends with a groove for a TPU anti-rattle strip.
  - **Longerons:** the 45° chamfer strip (z 100 to 116) on each side is a fixed panel. Flanges along its edges seat the panels above and below it, and it's screwed to both formers (one M3 along X at each end, from the cap side).
  - **Top plate (the lid):** the flat top from former to former. Four countersunk M3 go down into the two formers (the rear ones at Y ±47.5, outside the hat). Its side flanges seat the upper panels. It carries the hat and the ReSpeaker.
- **Removable flat panels**, by hand, no tools:
  - **Lower** (`panel_lower_l/_r`, the side wall): tongues into the floor-lip windows, plus 2 magnets into the longeron's lower flange. **The left one is the charge door.**
  - **Upper** (`panel_upper_l/_r`, the lid shoulder, with the vents): 2 magnets into the longeron's upper flange and 2 into the top plate's side flange.
  - **Magnets: 12 pairs** (24 × Ø10 × 2). One of each pair is glued into a frame flange pocket, the other into a pocket in a 1 mm boss on the panel's inner face (1.2 mm of skin stays behind it, so it doesn't show through). A pair holds about twice as hard as a magnet on a steel disc.
  - **Polarity rule:** every magnet in a **frame** part (longerons, top plate) goes in **N side out**; every magnet in a **panel** goes in **S side out**. Mark one face of the whole stack with a marker first, and check each pair attracts before the glue sets.
  - `panel_magnets = false` (in `parts/frame.scad`) switches the panels to Ø10 × 1 steel discs in printed locating rings instead: 12 magnets, weaker, but no polarity to get wrong.
- **Nose and tail caps** (`panel_front_l/_r`, `panel_rear_l/_r`): two countersunk M3 each, from outside into tabs of the formers. The tail halves rest on the I/O plate. The E-stop passes through the left nose cap, so unscrew its collar and lift the head out before taking that cap off.
- **ReSpeaker mount:** a flat ring on the lid, clamped by the cover's 3 M2 screws.
- **Light bar:** glued into the face slot from inside (CA or a bead of hot glue on the flange).

**Removing panels:** lower and upper panels come off by hand. The lid unit and caps need a screwdriver (TX2 work, nose and tail access).

## Printed parts (PETG)

Print at 0.2 mm layers, 3 perimeters (2.4 mm walls), 30–40 % gyroid infill and 5 top/bottom layers. Use 4 perimeters for the floor halves and the rear tower.

| Part | Qty | Orientation in the STL | Supports |
|---|---|---|---|
| `floor_left`, `floor_right` | 1 each | flat, as installed | none. 193 × 114 mm: the one exception to the 1 cm bed margin (about 1 mm spare at each end of the 195 mm X axis, test-fitted with a paper template), so watch the first layer at the ends |
| `splice_strap` | 1 | flat | none (joins left and right underneath) |
| `front_frame_l`, `front_frame_r` | 1 each | flat | none (two halves: the box nose is too wide for the bed in one piece) |
| `deck_spacer` | 6 | upright | none (free-standing: 4 under the floor, 2 under the front frame, each screwed to the part above and standing on a hole-free spot of the deck) |
| `rear_tower` | 1 | upright, as installed | small, under the E-stop plate's bottom edge |
| `io_plate` | 1 | flat, outer face down | none |
| `battery_hoop` | 2 | on its side | none |
| `speaker_pod_left/right` | 1 + 1 | as installed (foot on the bed, plate 5° off vertical) | none |
| `speaker_cup` | 2 | closed end on the bed (flange at the top) | none (sealed back box: protects the cone and magnet, keeps loose screws off the magnet, improves bass) |
| `respeaker_mount` | 1 | flat | none (3 mm ring) |
| `respeaker_cover` | 1 | top on the bed | none (faceted grille cap over the bare ReSpeaker board) |
| `light_bar` | 1 | flange on the bed; **clear or natural PETG** | none (diffuser; the LED strip sticks to the back of its flange); not needed with the Kinect |
| `fan_bracket` | 1 | fan plate flat on the bed, arm up | none |
| `lidar_hat` | 1 | as installed (floor on the bed) | none |
| `kinect_bracket` | 1 | upside down, shelf on the bed; only with the Kinect | none |
| `former_front_l/_r`, `former_rear_l/_r` | 1 each | standing on the seat ring (the seat tapers 45° into the band) | none |
| `longeron_l`, `longeron_r` | 1 each | standing on the lower flange's edge, strip near vertical | none: both flanges are steeper than 45° this way (outer face down they'd need supports under both). **Use a 5–8 mm brim** |
| `top_plate` | 1 | standing on a side flange's edge, plate vertical | none (flat, the side flanges would overhang). **Use a 5–8 mm brim** |
| `panel_lower_l`, `panel_lower_r` | 1 each | outer face down | none (the floor-hook tongues point up) |
| `panel_upper_l`, `panel_upper_r` | 1 each | outer face down | none |
| `tpu_strips` | 1 plate | flat; **print in TPU** | none. 13 strips: press them into the formers' seat grooves |
| `panel_front_l`, `panel_front_r` (or `…_kinect`) | 1 each | upside down, top on the bed | none expected (vertical face, 45° chamfers and visor walls); check the slicer preview |
| `panel_rear_l`, `panel_rear_r` | 1 each | upright, as installed: little bed contact, so **use a 5–8 mm brim** | none expected (45° lid chamfer) |

**Material:** print the top plate, upper panels and nose caps in **PETG**, since they sit near the TX2 heatsink (PLA softens at about 55–60 °C). PLA is fine for the lower panels.

**Print a test coupon first:** one magnet pocket, one M3 nut trap and a rail-clamp hole. Check the 0.25 mm PETG fit before committing 20 h of panels.

## Hardware

| Item | Qty | Notes |
|---|---|---|
| Ø10 × 2 mm N35+ disc magnets | 24 (+ spares) | 12 in the frame flanges (N out), 12 in the panel bosses (S out). With `panel_magnets = false`: 12, plus 12 Ø10 × 1 steel discs |
| M3 × 10 countersunk | 16 | top plate (4), nose caps (4), tail caps (4), into the formers; I/O plate → rear tower pads (4, nuts in the pads) |
| M3 × 20 | 4 | longerons → formers (along X, from the cap side, into a pilot in the longeron boss) |
| M3 × 10 countersunk | 6 | floor / front frame → free-standing deck spacers (self-tap into the spacer) |
| M3 × 12 | 4 | former feet → floor (nuts under the floor) |
| M3 × 8 + 20-series drop-in T-nuts | 6 | floor → rails (the rails have a 6.2 mm top slot) |
| M3 × 12 | 4 | TX2 → towers (the PCB holes are Ø3.95). The fan-bracket corner uses M3 × 16 |
| M3 × 10 | ~16 | floor splice (6), rear tower → floor (4), front frame → floor (2), hoops → floor (4) |
| M3 × 8 | ~10 | hub ears → floor (4), pods → floor (4), Kinect bracket → front frame (2) |
| M3 × 12 | 8 | speakers: frame → pod plate → back-cup flange (self-tap into the cup) |
| M3 × 4 | 4 | SSD bottom holes, up through the hoop bridges |
| M3 × 10 + nuts | 4 | lidar hat → lid (heads counterbored in the hat floor, nuts under the lid) |
| M2.5 × 12 + nuts | 4 | RPLidar → hat (screws from below, fitted before the hat goes on the lid; nuts in the bosses) |
| M2 × 20 + nut | 3 | ReSpeaker cover → board → mount ring → top plate, nut underneath |
| M2 × 6 self-tap | 2 | amp |
| M3 hex nuts | ~45 | |
| 22 mm E-stop, **one** NC contact block | 1 | contact box 32 × 35 × 35 deep (measured; the 32 side runs fore-aft, with about 1 mm to spare), Ø40 head; the bushing must clamp about 5.7 mm (cap skin + shelf). The body hangs above the TX2's front edge (bottom at Z 85) |
| 12 mm momentary button | 1 | TX2 power, in parallel with S4 (Ø12.2 hole; ≤ Ø15, ≤ 22 deep behind the plate) |
| 1.3" I²C OLED (SH1106/SSD1306) | 1 | TX2 status. Holes 30 × 27.5 (measured); board ≈ 35.5 × 33.5 and a centred 30.5 × 15.5 window assumed |
| 40 × 40 × 10 mm 12 V fan (2-wire) | 1 | front intake behind the nose-cap grille, blows back over the carrier. Runs from the rover board's IO4 2-pin output (pin 2 battery +, pin 1 MOSFET-switched −); `ugv02_fan` sets its speed from the TX2 temperature |
| Kinect v1 (Xbox 360), stripped | 1 | tilt motor and base removed; strapped to the bracket shelf with velcro through its slots |
| 3.3 V and 1.8 V regulator boards (LDO or mini buck, ≥ 0.5 A each) | 1 + 1 | Kinect lite power: the stripped board needs 5 V (from the buck), 3.3 V and 1.8 V. They sit on the Kinect bracket shelf |
| Daly 4S LiFePO4 BMS, 10 A, common port | 1 | **have it**; on the − line at the barrel junction (robot side), sensing the balance lead. See `../power/README.md` |
| Low-voltage cutoff board, high-side, ≥ 5 A | 0–1 | optional with the BMS; set to about 11.8 V, after the fuse. DIY: `../power/lvd.md` |
| INA219 breakout (0x40), stock 0.1 Ω shunt | 1 | in the battery + line after the 5 A slow-blow fuse; shares the TX2's J21 I²C and 3.3 V with the OLED (OLED 0x3C) |
| 50 mm full-range drivers (4–8 Ω, 25 mm deep, 44.5 mm square hole pattern) | 2 | |
| PAM8403 2 × 3 W amp board | 1 | **needed**: the 50 mm drivers are passive and the ReSpeaker jack is only a headphone/line output |
| XL4015/LM2596 buck, 5 V | 1 | (from the BOM) |
| 5.5 × 2.5 **solder-type** barrel plug, made into a 90° plug | 1 | TX2 DC jack (left edge): the plug plus its bend must stay within about 20 mm of the jack face. Wire leaves forward or back along the board edge |
| USB-A male **solder-type** plug, made 90° (wire down) | 1 | TX2 USB3 (left edge) → hub, same 20 mm limit |
| Micro-USB male **solder-type** plug, made 90° (wire down) | 2 | TX2 OTG (left edge) → ESP32; hub → ReSpeaker (drops through the lid slot) |
| USB-A male **solder-type** plugs, made 90° | 4 | hub A ports face the right wall with ~10 mm to spare: bend each wire along the wall (rear or forward) |
| Hub input plug, made 90° | 1 | faces the battery with ~13 mm |
| 3.5 mm stereo plug, 90° (solder-type) | 1 | ReSpeaker audio out → amp, through the lid slot |

**DIY 90° plugs:** no moulded right-angle plugs were available, so use solder-type plugs without their plastic covers. Solder thin silicone wire to the tabs so it leaves sideways, then fix the bend with heat-shrink or hot glue (that is also the strain relief). Measure each finished plug from its mating face to the outside of the bend; it must fit the gap listed. Ready-made 90° USB-A and 5.5 × 2.5 adapters (male → female) also work if you find them.
| RP-SMA bulkhead ↔ RP-SMA pigtail, ~30 cm | 2 | TX2 Wi-Fi from the carrier's antenna bracket (left edge) to the rear bulkhead (one crosses to the right hole) |
| SMA bulkhead pigtail, 15 cm | 1 | rover antenna, if its lead won't reach |
| 4-wire Dupont extension, 10–15 cm | 1–2 | rover OLED; TX2 OLED from J21 |
| Rover 0.91" OLED (stock, moved from the deck) | 1 | board 46 × 14, 2 screws 40 apart (measured) |
| Short USB extension (male/female) | 1 | ReSpeaker on the removable top plate |
| SATA data + power cable, 20 cm | 1 | (from the BOM) |
| Zip ties (2.5 mm) | ~20 | floor and mast-leg tie slots |

## Assembly order

1. Glue the magnets: N side out in the frame flanges, S side out in the panel bosses (check each pair attracts). Press the M3 nuts into their traps.
2. Bolt the two floor halves to the rails with T-nuts, then join left and right with the **splice strap** underneath.
   - **Deck spacers (free-standing):** screw a spacer under the floor at each of its 4 countersunk holes (X −81, Y ±45 and X 47, Y ±65) and under each front-frame half (X 96, Y ±10), M3 × 10 countersunk from above. They just stand on the deck plate, on spots with no hole or slot; nothing is screwed into the rover, so with the rail bolts out the whole body lifts off. Fit them before the battery and hub, which sit over some of them.
   - Drop an M3 nut into each of the two pockets in the **front frame**'s tongue, slide the tongue into the floor rabbet (the floor's nut slots ride over the nuts) and bolt down through the floor.
3. **Rover I/O relocation:**
   - Unscrew the stock switch, charge port, OLED and antenna from the deck. Pass them up out of the chassis through the deck's display cut-out and the rear floor hole right behind it, into the bulkhead.
   - Bolt the **rear tower** (4 × M3). Drop M3 nuts into the 4 pad pockets (top pads from above, bottom pads from the inboard side).
   - Mount the switch, charge port, button, OLEDs and antennas on the **I/O plate** on the bench, then screw the plate to the pads (4 × M3 × 10 countersunk from outside).
4. Run the under-floor cables (see below) **before** anything else goes on the floor. That includes the ESP32 USB through the driver-board access hole.
5. Bolt the hub to the right floor with the amp on its lid. Put the **battery hoops** over the LiFePO4, then screw the SSD to the hoop bridges. Fit the buck, the **Kinect bracket** and the **speaker pods**.
6. Fit the **TX2 carrier** on the towers (4 × M3 × 12; the front-right corner also clamps the **fan bracket**). Connect the 90° DC plug and the 90° USB plugs.
7. Strap the Kinect onto its shelf (if fitted). Glue the **light bar** into the face slot of the nose caps and lay the LED strip in its channel.
8. **Frame:** screw the four former halves to the floor, then the longerons to the formers. Press the TPU strips into the formers' seat grooves.
   - **Lid unit** (on the bench): mount the lidar on the **hat** (4 × M2.5 from below), then bolt the hat onto the top plate (4 × M3, nuts underneath), plug the 7-pin cable in from below through the slot (left side with the head pointing forward, 18 mm forward of the tail-left standoff). Clamp the ReSpeaker (ring, board, cover) with its 3 M2 screws. Plug the USB and audio, leave service loops, then screw the lid down (4 countersunk M3).
9. **Caps:** fit the tail halves (rest on the I/O plate, 2 M3 each) and the nose halves (2 M3 each). Then fit the **E-stop**: head down through the left nose cap's top and the shelf under it, collar tightened from below (reach in through the front former with the lid off), contact block clipped on, NC wired into the TX2 supply.
10. **Panels:** upper panels onto their magnets, then lower panels (tongues into the floor lip, then swing onto the magnets).

## Cable plan

These runs are drawn in colour in `internals_iso.png` (`show_cables=true`; the waypoints are in `vitamins/cables.scad`). The **raceway** is the 10 mm gap under the floor.

| From → to | Route |
|---|---|
| Barrel junction − → **BMS** B− (BMS P− = TX2-side ground) | Short, both in the left-rear corner |
| Battery → fuse → **INA219 shunt** → **E-stop (NC)** → TX2 DC jack | Up behind the battery at the rear, forward along the left wall outboard of the carrier, up to the E-stop block under the nose top, then back down to the jack at the front-left (90° plug) |
| E-stop → **buck** (nose) | Straight down the nose, ahead of the TX2 board |
| Buck 5 V → hub DC, amp, Kinect (+ its 3.3 V / 1.8 V regulators) | Short runs in the nose and right floor |
| Rover board IO4 output → 12 V fan | 2-pin lead from the board in the chassis up to the fan bracket in the nose (red to pin 2, battery +) |
| TX2 USB3 → hub in | 90° plug at the left edge, down past the battery's front end to the hub's +Y input face |
| Hub → **RPLidar** | The 7-pin cable plugs into the lidar's underside (left side, 18 mm forward of the tail-left standoff, outer edge in line with it) inside the hat; the wires go down through the slot in the hat floor and the lid, then down behind the TX2 rear edge (ahead of the beam) to the USB adapter and the hub. Leave a service loop: the lid unit lifts off. The plug's depth below the standoffs is still estimated (10 mm) |
| TX2 micro-USB **OTG** → **ESP32** | From the OTG port on the TX2's left edge, down the left wall, through the left pass-hole, along the raceway and down the driver-board access hole to its USB-C port |
| Hub → **Kinect** | Forward along the right floor and up beside the Kinect bracket |
| Hub → **ReSpeaker** | Up past the fan to the slot in the top plate (90° micro-USB). **Leave a service loop or a USB joint**: the top plate lifts off with it |
| ReSpeaker 3.5 mm → amp → speakers | From the top-plate slot down to the amp on the hub. Right speaker is direct; the left one crosses under the floor via the raceway |
| SSD → TX2 SATA | From the SSD on the battery, round the carrier's left-rear corner |
| J21 3.3 V + I²C → TX2 OLED and INA219 (in parallel); rear button → S4 | Along the right edge over the carrier (J21 and S4 are on the right/front edge), down between the mast legs to the bulkhead |
| Rover switch, charge port, OLED, antenna | Up through the deck's display cut-out (X −86.8…−65.5) and the rear floor hole behind it → bulkhead (≈ 10 cm extension for the OLED). The battery's rear end overhangs the front of the cut-out, so feed them out at its back edge |
| TX2 Wi-Fi | Carrier antenna bracket (left edge) → back along the left wall → 2 × RP-SMA pigtails → bulkhead |

The zip-tie slots are in the floor along the left run and in both mast legs at z 50, 90 and 130.

## Measure before printing

These are estimates where no official drawing was found. Each one is a single parameter:

| What | Parameter | Current | Why it matters |
|---|---|---|---|
| TX2 heatsink + fan height above the PCB | `tx2_sink_h` | 45 | lid clearance (currently about 5 mm of air over the fan, under the lid; the hat floor and ReSpeaker plug slot keep clear of the fan) |
| E3326 lens position beside J26 and its height | `tx2_cam_b`, `tx2_lens_h` | board (158, 71), 15 above the PCB | camera window and `camera_link` |
| What's on the carrier's front-left corner under the E-stop | n/a | not modelled | the E-stop body bottom is at z 90, PCB top at 73.6 |
| Stripped Kinect size and lens positions | `kinect_dims`, `kinect_*_y` | 230 × 40 × 34, IR ±38 | bracket, nose slot and `kinect_link` |
| RPLidar scan plane above the mount face | `lidar_scan_h` | 37 | `laser_frame` z, **most important for SLAM** |
| RPLidar motor boss under the base | `lidar_boss_x/drop` | tail, 6 | hat boss height (`hat_boss_h`, 7) |
| USB-HUB-4U ear slot positions | `hub_slots` | ±39.5 × ±14 | hoop spacing |
| ReSpeaker hole diameter | `rs_holes` | M2 | |
| 50 mm driver hole pattern and depth | `spk_hole_sq`, `spk_depth` | 44.5, 25 (measured) | pod, cup and grille |
| Rover switch / charge / antenna hole sizes | `deck_io` | 12.2 / 8.2 / 6.6 | bulkhead cut-outs (taken from the DXF circles) |
| 20 × 10 rail and its slot | `rail_*` | DXF | the DXF shows a 20 mm wide profile with a 6.2 mm top slot |

**Sources:**
- Deck holes, rails and overall dimensions: `UGV02 DXF.dxf` and the PDF, extracted with `tools/dxf_holes.py`.
- TX2 carrier: NVIDIA assembly drawing 145-62597-0000-000 (P2597).
- RPLidar A1M8: Slamtec 2D drawing.
- ReSpeaker v2.0: Seeed wiki drawing.
- USB-HUB-4U: Waveshare outline drawing.
- 2.5" SSD: SFF-8201.

## Battery and charging

The pack is a ProRange 12.8 V 6000 mAh **4S LiFePO4 with no BMS inside** (the "protected" label on it is wrong). An external Daly 4S BMS now protects it (below). Three ~12 cm leads leave the top face at the middle of one short edge:
- a **female barrel socket**: robot power, and the charging lead;
- the **5-pin JST-XH balance lead**;
- the red main connector, which isn't used: insulate it and tuck it away.

**Mounting:** fit the pack with its lead edge toward the **rear**. The leads run under the TX2 board's rear edge to a parking spot on the floor in the **left-rear corner** (x ≈ −98, y ≈ 55–72), between the corner chamfer and the TX2's rear-left tower. There the barrel junction (battery socket ↔ robot power harness) and the balance plug stand upright, held by a zip tie through the floor slot. The BMS board sits beside them, on the robot side of the junction: the junction's − wire goes to its B−, and the balance plug goes to its sense adapter. Check its footprint against the corner before fixing it down (velcro or a zip tie).

**Charging (iMax B6 mini):**
1. Lift off `panel_lower_l`, the charge door: pull its top edge off its two magnet pairs and tilt it off the floor hooks, no tools.
2. Unplug the balance lead from the BMS adapter (this powers the TX2 side off), **then** the barrel junction. Connect the battery's barrel lead and balance lead to the B6 mini; the BMS is out of the circuit while charging. Afterwards, plug the junction in first, then the balance lead. A barrel-to-banana/XT60 adapter for the charger leads helps.
3. Charge in **LiFe mode, 4S, balance charge** (3.6 V per cell, 14.4 V) at **2–3 A** (6 A is the pack's 1C maximum). The battery never moves.

**Protection, from first to last:**
- **Software:** the power node warns below 12.4 V and, below 12.0 V for 30 s, has the host power the TX2 off cleanly (15 s countdown on the OLED).
- **LVD (optional):** a high-side cutoff board at about 11.8 V after the fuse also cuts the hub, buck and amp, which software can't. A DIY one from on-hand parts is in `../power/lvd.md`. Without it, unplug the balance lead from the BMS (then the barrel junction) after a low-battery shutdown.
- **BMS:** the Daly 4S cuts per cell (about 2.0–2.5 V; check its label), plus overcharge and short-circuit protection. Wiring rules and the ground rule (everything on P−) are in `../power/README.md`.
- **Balance:** the BMS only balances weakly near full charge, so the B6 mini's balance charge is what keeps the cells even. Balance-charge every time.

## Power: fuse and INA219

Peak draw from a 4S LiFePO4 (≈ 12.8 V) is about 2.8 A: the TX2 plus SSD at about 1.7 A, and the 5 V buck (lidar, ReSpeaker, Kinect lite, amp at full volume, OLED) at about 1.1 A. The 12 V fan (about 0.1 A) runs from the rover board, not this line. Switch-on inrush comes on top of that, from the TX2's input and the 1000–2200 µF buffer capacitor. **Use a 5 A time-delay (slow-blow) blade fuse**; 3 A would blow at random. With a 3S pack the currents are about a third higher, so stay at 5 A.

The INA219 keeps its stock **0.1 Ω shunt**, which tops out around 3.2 A (`shunt_ohms: 0.1` in `power.yaml`). That covers the 2.8 A peak with little headroom: switch-on inrush can briefly exceed it, and the power node reports an overflow then. A 0.05 Ω shunt (6.4 A range) would give headroom; set `shunt_ohms` to match if it is ever swapped. The OLED (0x3C) and INA219 (0x40) share J21's 3.3 V, SDA and SCL. They draw about 20 mA together, well within what the 3.3 V pin supplies.

## Lidar vs Kinect IR

**Short answer: no practical interference.** The RPLidar A1's laser is about 785 nm. The Kinect v1 projects an 830 nm dot pattern that its IR camera sees through a narrow-band filter. They coexist on plenty of robots; at worst the Kinect's IR image shows the lidar's dot faintly. The A1 also uses a modulated, filtered receiver, so the Kinect's steady pattern doesn't affect its ranging. The Kinect sits well below the scan plane (bar top at z 76, scan at 173), so the lidar beam never shines into it directly. If you ever see a stray hole in the depth image where the lidar dot lands, it's a pixel or two and passes as the head spins.

## Known compromises

- The TX2 dev-kit carrier is 170 × 170 mm and its I/O plugs come out of its left edge, so the body is wide: about 234 × 202 mm in plan, plus the Kinect bar (±115) and the lidar tail. The box (this branch) is lower again: lid 126 (the angular body's plateau was 140), scan plane 173 (164.6 with the sunken well), lidar top about 186 above the deck.
- With `hex_lighten=true`, each panel takes about 3–4 minutes to render in OpenSCAD 2021 (CGAL); `assembled_iso_hex.png` shows that look. A newer OpenSCAD with the manifold backend is much faster.
- The camera window is a 56 × 36° FOV pyramid from a lens about 46 mm behind the nose skin, open over its full height (its bottom edge follows the cone, about 74 above the deck), so the floor ahead is in view; ray-checked clear of every printed part. With the Kinect fitted, the bar's top fills the bottom ~6° of the image. Change `cam_hfov` / `cam_vfov` if the real lens differs.
- The top plate carries the ReSpeaker, so its USB and audio need a service loop or an inline joint.
