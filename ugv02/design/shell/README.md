# UGV02 shell: faceted printed body and hardware mounts

This is an OpenSCAD model of everything that sits on the UGV02 deck. It has two layers:

- **Bolted structure:** the floor, the TX2 towers, the rear tower (I/O bulkhead, lidar mast and E-stop), the battery hoops (which also carry the SSD), the speaker pods, the fan bracket, the sunken lidar well and the Kinect bracket.
- **Eight faceted shell panels:** front, side and rear, each split in two to fit the bed. They hook into the floor at the bottom and hold with 18 Ø10 × 2 mm magnets.

All printed parts are PETG. Each fits a 195 × 175 × 175 bed **with a 1 cm margin on every side** (175 × 155 × 165), and `render.sh` enforces that.

Two switches in `params.scad` (or `-D name=value`):
- `hex_lighten = true`: bold 12 mm hex holes with 3 mm webs through the floor plates and shell panels, for much shorter prints. Solid borders stay at edges, seams, magnets, hooks, screws and every cut-out. Set it to `false` for solid parts, which also renders much faster.
- `with_kinect = false`: the first print has no Kinect. Set it to `true` once the Kinect lite exists, then print `panel_front_l_kinect`, `panel_front_r_kinect` and `kinect_bracket`. Those are the only differences, plus two nut traps in the front frame that are always there.

![assembled](renders/assembled_iso.png)
![exploded](renders/exploded_iso.png)

Other views are in `renders/`: `assembled_rear`, `assembled_side`, `assembled_top`, `internals_iso` (shell hidden, cable runs shown) and `exploded_rear`.

## Files

| Path | What it is |
|---|---|
| `ugv02_shell.scad` | Top level. `part="assembly"` (default) or a part name; `explode=0..1`; `show_shell`, `show_vitamins`, `show_cables`, `show_scan`; `check` / `check_parts` collision modes |
| `params.scad` | All shared dimensions: bed, PETG fits, magnets, fasteners, DXF deck features, shell facet outline, seams |
| `lib/facets.scad` | The shell body as an intersection of facet half-spaces. Insetting every plane gives an exact uniform skin. `shell_section()` gives exact 2D footprints |
| `lib/panels.scad` | Panel regions, seam ribs and seam magnet placement (rays to a fixed skin depth) |
| `lib/fasteners.scad`, `lib/magnets.scad` | Hole, nut-trap and magnet-pocket cutters |
| `parts/structure.scad` | Bolted parts and the internal layout (battery, hub, SSD, buck, speakers, fan, E-stop, rear I/O) |
| `parts/panels.scad` | The panels, with the camera window, ReSpeaker pocket, fan grille, speaker grilles, vents, E-stop opening and bulkhead window |
| `vitamins/` | Bought-in parts at real dimensions (see sources below), including the Kinect placeholder, and the cable runs |
| `lib/styles.scad`, `options.scad` | Shell shape styles (profile → facet planes) and the option renders |
| `frames.yaml` | Sensor poses for the URDF (`laser_frame`, `camera_link`, `respeaker_link`, speakers) |
| `render.sh` | Exports every print-oriented STL to `stl/` (gitignored), checks bed fit, renders `renders/*.png` |
| `../tools/` | Pure-Python helpers: `dxf_holes.py` (deck features from the DXF), `stl_bbox.py` (bed check), `stl_islands.py` (lists collision pieces) |

```bash
cd ugv02/design/shell
./render.sh                 # all STLs + bed check + views (~10 min with OpenSCAD 2021)
./render.sh panel_left      # one part
openscad ugv02_shell.scad   # GUI; set explode in the Customizer
# collision checks (each should report "Volumes: 1", i.e. nothing but the empty outer volume)
openscad -D check=true -D show_scan=false -o /tmp/c.stl ugv02_shell.scad   # vitamins vs printed parts
openscad -D check_parts=true -o /tmp/c2.stl ugv02_shell.scad               # panels vs structure
python3 -I ../tools/stl_islands.py /tmp/c.stl                              # where any overlaps are
```

## Layout

**Coordinates (deck frame, mm):**
- **Origin:** the centre of the UGV02 top plate, on its top surface. That's the middle of the 252.45 mm overall length and halfway between the side rails, which are 203 mm apart. The plate top is about 84 mm above the ground.
- **Axes:** +X forward, +Y the rover's left, +Z up (REP-103).
- **Rear:** the end of the deck with the switch, charger, antenna and screen.
- **TX2 points:** these use NVIDIA's board coordinates (origin at a board corner, X along the button/J21 edge, I/O edge at Y = 170.18), converted with `tx2_to_deck()`.

| Level (z) | What sits there |
|---|---|
| 0 | UGV02 deck plate. The 20 × 10 side rails sit at Y ±101.5, X ±72 |
| 0–10 | **Raceway**: the gap under the floor, used for cables. Pass-holes at the rear, nose-left, left and right-rear |
| 10–14 | **Floor**: four pieces (left/right × rear/front of X −12), bolted to the rail slots with M3 drop-in T-nuts and joined by straps underneath (one along Y = 0, one across each X −12 joint). Hex-lightened when `hex_lighten` is on. **Front frame** under the nose |
| 10–14 | **Driver-board access hole** in the floor (X 33…70, Y ±30). It sits over the deck cut-out where the ESP32 board's two USB-C ports (ESP32 and LIDAR) face forward. Cables drop into the raceway here; lift the battery (2 hoops, 4 screws) to reach the board |
| 14–59 | LiFePO4 155 × 75 × 45, lying flat, left of centre (X −85…70, Y −15…60) |
| 14–42 | USB-HUB-4U flat on the right floor (X −9…77, Y −75…−27). The four A ports face the right wall: use right-angle plugs. The USB-B/DC input faces the battery. The PAM8403 amp sits on the hub's lid |
| 14–76 | Speaker pods on the lower chine facets (left X −10, right X −45 behind the hub). Buck converter on the front frame in the nose |
| 42–76 | **Kinect lite** bar across the nose as a chin (X 100…140, ±115 wide), on a bolted bracket off the front frame |
| 62.5–69.5 | 2.5" SSD flat on the two battery-hoop bridges |
| 72 | **Jetson TX2 carrier PCB** on 4 printed towers at its mini-ITX holes. It isn't rotated: the camera (E3326, flat on J22, sensor beside J26) looks forward at z 88.6, and the I/O edge (DC jack at the front-left corner, USB3, antennas) faces the rover's **left**. The board is shifted 4 mm right so right-angle plugs fit inside the left wall |
| 76–88 | Chine and near-vertical wall (widest, ±101): room for the right-angle plugs on the TX2's left edge. The nose chin line is at z 76, with a large flat nose face (cut 32 mm back, leaning back 12°) |
| 140 | Plateau. The ReSpeaker sits flush in the canopy (X 50) |
| 122.6–142 | **Lidar well**: the lidar sits *in* the body at the rear, on a tray bolted to the rear-tower beam. Its floor clears the TX2 heatsink, and its tail overhangs the rear wall by about 32 mm |
| 164.6 | RPLidar scan plane, clear of everything (plateau 140, ReSpeaker 145, antenna tips ≈ 145). Lidar top ≈ 177 |

**Rear wall (I/O bulkhead, bolted and flush with the skin), seen from behind.** From the rover's left (+Y) to its right (−Y):

| Row | Left (+Y) ← → Right (−Y) |
|---|---|
| Top | TX2 0.96" OLED · rover 0.91" OLED |
| Middle | rover SMA antenna (far left) |
| Bottom | TX2 RP-SMA (far left) · rover power switch · DC charge port · TX2 power button · TX2 RP-SMA (far right) |

The antennas sit low so the whips, swivelled up and 15° outboard, stay below the lidar scan plane and clear the well's tail. The 22 mm E-stop sits higher up, on the tail rake (offset right). It's mounted on the rear tower, not the magnetic panel, so slapping it can't knock the panel off.

### What is bolted and what is magnetic

- **Bolted** (M3 with captive hex nuts, no heat-set inserts): everything that carries load or sets a sensor's pose. That covers the floor, the TX2 towers, the rear tower with the lidar mast and E-stop, the lidar well, the Kinect bracket, the hoops, the pods and the fan bracket. A spinning lidar on magnets would creep and quietly ruin SLAM.
- **Shell panels (8):**
  - **Bottom edges hook, they don't stick.** Each side and front panel has tongues on its bottom edge that go through windows in the floor lip (6 mm tall). Tilt the panel in tongues-first, then swing it upright; it can't lift off at the bottom. The rear panels rest on the I/O bulkhead.
  - **Ribs align.** Every seam has overlapping ribs, which take the sideways load and keep the panels flush.
  - **Magnets only stop lifting:** **18 magnets** (9 pairs) of Ø10 × 2, glued with CA into Ø10.25 × 2.2 pockets. The pairs sit at the front↔side seams (1 per side), the top spine (2), the rear↔side seams (1 per side), the side mid-seams (1 per side) and the nose centreline (1).
  - The ReSpeaker rides on the front halves, straddling their centre seam; its screws lock the two halves together.

**Magnet polarity:** each pocket with a small dimple beside it gets its magnet **N side out**, and each plain pocket gets **S side out**. Dimpled and plain pockets always face each other, so every pair attracts.

**Panel split** (for the bed margin):
- the front splits left/right on the centreline;
- each side splits at X 30 into a rear half (with the top) and a front half (below the canopy);
- the rear splits left/right on the centreline (its two halves are separated by the E-stop opening and the bulkhead window anyway).

**Fitting order:** left and right rear halves first (they meet at the spine), then the side front halves, then the rear halves, then the two front halves.

## Printed parts (PETG)

Print at 0.2 mm layers, 3 perimeters (2.4 mm walls), 30–40 % gyroid infill and 5 top/bottom layers. Use 4 perimeters for the floor halves and the rear tower.

| Part | Qty | Orientation in the STL | Supports |
|---|---|---|---|
| `floor_left_r`, `floor_left_f`, `floor_right_r`, `floor_right_f` | 1 each | flat, as installed | none |
| `xsplice_strap` | 2 | flat | none (joins each floor half's two pieces underneath) |
| `splice_strap` | 1 | flat | none (joins left and right underneath) |
| `front_frame` | 1 | flat | none |
| `deck_spacer` | 11 | upright | none (optional: they only matter if you bolt through to the deck) |
| `rear_tower` | 1 | upright, as installed | small, under the E-stop plate's bottom edge |
| `battery_hoop` | 2 | on its side | none |
| `speaker_pod_left/right` | 1 + 1 | as installed (foot on the bed, plate 5° off vertical) | none |
| `fan_bracket` | 1 | as installed (foot pad + plate edge on the bed) | none |
| `lidar_well` | 1 | as installed (floor on the bed) | none |
| `kinect_bracket` | 1 | as installed (feet on the bed), only with the Kinect | small, under the shelf |
| `panel_front_l`, `panel_front_r` (or `…_kinect`) | 1 each | **upside down**, top on the bed | tree supports touching the build plate only |
| `panel_left_r`, `panel_right_r` | 1 each | **upside down**, top on the bed | tree supports touching the build plate only |
| `panel_left_f`, `panel_right_f` | 1 each | upside down, on their flat canopy-seam edge | tree supports touching the build plate only |
| `panel_rear_l`, `panel_rear_r` | 1 each | upright, as installed | small, under the seam ribs |

**Print a test coupon first:** one magnet pocket, one M3 nut trap and a rail-clamp hole. Check the 0.25 mm PETG fit before committing 20 h of panels.

## Hardware

| Item | Qty | Notes |
|---|---|---|
| Ø10 × 2 mm N35+ disc magnets | 18 (+ spares) | 9 seam pairs; the bottom edges hook into the floor lip instead |
| M3 × 8 + 20-series drop-in T-nuts | 6 | floor → rails (the rails have a 6.2 mm top slot) |
| M3 × 12 | 4 | TX2 → towers (the PCB holes are Ø3.95). The fan-bracket corner uses M3 × 16 |
| M3 × 10 | ~24 | floor splice (6), floor X-splices (8), rear tower → floor (4), front frame → floor (2), hoops → floor (4) |
| M3 × 8 | ~18 | hub ears → floor (4), pods → floor (4), speakers → pods (8, self-tap), Kinect bracket → front frame (2) |
| M3 × 4 | 4 | SSD bottom holes, up through the hoop bridges |
| M3 × 12 | 2 | lidar well → rear-tower beam (nuts trapped in the beam) |
| M2.5 × 8 + nuts | 4 | RPLidar → well (screws from below, nuts in the bosses) |
| M2 × 6 self-tap | 5 | ReSpeaker (3), amp (2) |
| M3 hex nuts | ~45 | |
| 22 mm E-stop, **one** NC contact block | 1 | ≤ 30 mm deep behind the panel. A stacked second block hits the TX2 heatsink |
| 16 mm momentary button | 1 | TX2 power, in parallel with S4 |
| 0.96" I²C OLED (SSD1306) | 1 | TX2 status |
| 40 × 40 × 10 mm 5 V fan | 1 | front intake behind the canopy grille, blows back over the carrier |
| Kinect v1 (Xbox 360), stripped | 1 | tilt motor and base removed; strapped to the bracket shelf with velcro through its slots |
| 5 V → 12 V boost module (≥ 1 A) | 1 | Kinect power (it needs 12 V) |
| 50 mm full-range drivers (4–8 Ω, ≤ 28 mm deep, 44.5 mm square hole pattern) | 2 | |
| PAM8403 2 × 3 W amp board | 1 | **needed**: the 50 mm drivers are passive and the ReSpeaker jack is only a headphone/line output |
| XL4015/LM2596 buck, 5 V | 1 | (from the BOM) |
| 5.5 × 2.5 **right-angle** barrel plug | 1 | the TX2 DC jack is on the left edge; a plug body must stay within about 14 mm of the jack face |
| USB-A **down-angle** (90°) cable, ~20 cm | 1 | TX2 USB3 (left edge) → hub, for the same reason |
| USB-A **right-angle** plugs/cables | 4 | hub A ports face the right wall with ~15 mm to spare |
| RP-SMA bulkhead ↔ RP-SMA pigtail, ~30 cm | 2 | TX2 Wi-Fi from the carrier's antenna bracket (left edge) to the rear bulkhead (one crosses to the right hole) |
| SMA bulkhead pigtail, 15 cm | 1 | rover antenna, if its lead won't reach |
| 4-wire Dupont extension, 10–15 cm | 1–2 | rover OLED; TX2 OLED from J21 |
| Short USB extension (male/female) | 1 | ReSpeaker on the removable canopy |
| SATA data + power cable, 20 cm | 1 | (from the BOM) |
| Zip ties (2.5 mm) | ~20 | floor and mast-leg tie slots |

## Assembly order

1. Glue in all the magnets, checking polarity (see above). Press the M3 nuts into their traps.
2. Join each floor half's two pieces with an **xsplice strap** underneath, bolt the halves to the rails with T-nuts, then join left and right with the **splice strap** underneath.
   - The deck spacers are optional, for bolting through to the deck plate; that needs the top plate off.
   - Slide the **front frame**'s tongue into the floor rabbet and bolt it.
3. **Rover I/O relocation:**
   - Unscrew the stock switch, charge port, OLED and antenna from the deck. Feed their leads up the rear pass-hole into the bulkhead.
   - Bolt the **rear tower** (4 × M3) and mount the I/O items, the E-stop and the button.
4. Run the under-floor cables (see below) **before** anything else goes on the floor. That includes the ESP32 USB through the driver-board access hole.
5. Bolt the hub to the right floor with the amp on its lid. Put the **battery hoops** over the LiFePO4, then screw the SSD to the hoop bridges. Fit the buck, the **Kinect bracket** and the **speaker pods**.
6. Fit the **TX2 carrier** on the towers (4 × M3 × 12; the front-left corner also clamps the **fan bracket**). Connect the right-angle DC plug and the down-angle USB.
7. Bolt the **lidar well** onto the rear-tower beam (2 × M3 × 12), then mount the lidar from below (4 × M2.5) and run its ribbon to the cable hole. Strap the Kinect onto its shelf.
8. Fit the panels in this order: left and right (they meet at the spine), then rear, then front (it carries the ReSpeaker, so plug its USB/audio joint first).

## Cable plan

These runs are drawn in colour in `internals_iso.png` (`show_cables=true`; the waypoints are in `vitamins/cables.scad`). The **raceway** is the 10 mm gap under the floor.

| From → to | Route |
|---|---|
| Battery → fuse → **E-stop (NC)** → TX2 DC jack | Up behind the battery at the rear, to the E-stop block, then forward along the left wall, outboard of the carrier, to the jack at the front-left (right-angle plug) |
| E-stop → **buck** (nose) | Down the rear pass-hole, along the raceway, up the nose-left pass-hole |
| Buck 5 V → hub DC, amp, fan; 12 V boost → Kinect | Short runs in the nose and right floor. The fan can also take 5 V from J21 |
| TX2 USB3 → hub in | Down-angle plug at the left edge, down past the battery's front end to the hub's +Y input face |
| Hub → **RPLidar** | Up behind the TX2 rear edge to the lidar well's cable hole. The lidar's 7-pin ribbon runs forward from its tail connector beside the base |
| Hub → **ESP32** | Down the right-rear pass-hole, along the raceway, then down through the driver-board access hole to its USB-C port |
| Hub → **Kinect** | Forward along the right floor and up beside the Kinect bracket |
| Hub → **ReSpeaker** | Up the right side, under the canopy. **Leave a service loop or a USB joint**: the canopy lifts off |
| ReSpeaker 3.5 mm → amp → speakers | Down the right side to the amp on the hub. Right speaker is direct; the left one crosses under the floor via the raceway |
| SSD → TX2 SATA | From the SSD on the battery, round the carrier's left-rear corner |
| J21 I²C → TX2 OLED; rear button → S4 | Along the right edge over the carrier (J21 and S4 are on the right/front edge), down between the mast legs to the bulkhead |
| Rover switch, charge port, OLED, antenna | Deck holes → raceway → rear pass-hole → bulkhead (≈ 10 cm extension for the OLED) |
| TX2 Wi-Fi | Carrier antenna bracket (left edge) → back along the left wall → 2 × RP-SMA pigtails → bulkhead |

The zip-tie slots are in the floor along the left run and in both mast legs at z 50, 90 and 130.

## Measure before printing

These are estimates where no official drawing was found. Each one is a single parameter:

| What | Parameter | Current | Why it matters |
|---|---|---|---|
| TX2 heatsink + fan height above the PCB | `tx2_sink_h` | 45 | plateau clearance (currently about 18 mm of air over the fan) |
| E3326 lens position beside J26 and its height | `tx2_cam_b`, `tx2_lens_h` | board (158, 71), 15 above the PCB | camera window and `camera_link` |
| What's on the carrier's rear (−X) edge under the E-stop | n/a | not modelled | the E-stop body bottom is at z 82, PCB top at 73.6 |
| Stripped Kinect size and lens positions | `kinect_dims`, `kinect_*_y` | 230 × 40 × 34, IR ±38 | bracket, nose slot and `kinect_link` |
| RPLidar scan plane above the mount face | `lidar_scan_h` | 37 | `laser_frame` z, **most important for SLAM** |
| RPLidar motor boss under the base | `lidar_boss_x/drop` | tail, 6 | well-floor clearance hole |
| USB-HUB-4U ear slot positions | `hub_slots` | ±39.5 × ±14 | hoop spacing |
| ReSpeaker hole diameter | `rs_holes` | M2 | |
| 50 mm driver hole pattern and depth | `spk_hole_sq`, `spk_depth` | 44.5, 28 | pod and grille |
| Rover switch / charge / antenna hole sizes | `deck_io` | 12.2 / 8.2 / 6.6 | bulkhead cut-outs (taken from the DXF circles) |
| 20 × 10 rail and its slot | `rail_*` | DXF | the DXF shows a 20 mm wide profile with a 6.2 mm top slot |

**Sources:**
- Deck holes, rails and overall dimensions: `UGV02 DXF.dxf` and the PDF, extracted with `tools/dxf_holes.py`.
- TX2 carrier: NVIDIA assembly drawing 145-62597-0000-000 (P2597).
- RPLidar A1M8: Slamtec 2D drawing.
- ReSpeaker v2.0: Seeed wiki drawing.
- USB-HUB-4U: Waveshare outline drawing.
- 2.5" SSD: SFF-8201.

## Lidar vs Kinect IR

**Short answer: no practical interference.** The RPLidar A1's laser is about 785 nm. The Kinect v1 projects an 830 nm dot pattern that its IR camera sees through a narrow-band filter. They coexist on plenty of robots; at worst the Kinect's IR image shows the lidar's dot faintly. The A1 also uses a modulated, filtered receiver, so the Kinect's steady pattern doesn't affect its ranging. The Kinect sits well below the scan plane (bar top at z 76, scan at 164.6), so the lidar beam never shines into it directly. If you ever see a stray hole in the depth image where the lidar dot lands, it's a pixel or two and passes as the head spins.

## Shape options

`options.scad` and `./render.sh options` render the shell styles from `lib/styles.scad` (skin only) into `renders/options/`. The chosen style ("current" body + flare nose with a larger flat face) is the one in `params.scad` (`shell_body()`). The other styles were drawn at the rev-1 heights.

## Known compromises

- The TX2 dev-kit carrier is 170 × 170 mm and its I/O plugs come out of its left edge, so the body is wide: about 258 × 202 mm in plan, plus the Kinect bar (±115) and the lidar tail. Rev 2 lowered it: plateau 140 (was 160), scan plane 164.6 (was 217), lidar top about 177 (was 229) above the deck.
- With `hex_lighten`, each panel takes about 3–4 minutes to render in OpenSCAD 2021 (CGAL), so most PNG views are rendered solid and `assembled_iso_hex.png` shows the lightened look. A newer OpenSCAD with the manifold backend is much faster.
- The camera window is a 56 × 36° FOV pyramid from a lens about 43 mm behind the nose skin. Shrink `cam_hfov` / `cam_vfov` if you want a smaller hole.
- The front canopy carries the ReSpeaker, so its USB and audio need a service loop or an inline joint.
