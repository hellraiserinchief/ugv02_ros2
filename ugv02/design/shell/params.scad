// UGV02 shell: every shared dimension lives here.
//
// Coordinate frame ("deck frame"): origin at the centre of the UGV02 top plate,
// on its top surface. +X forward, +Y left, +Z up (REP-103), units in mm.
// Deck features come from 'UGV02 DXF.dxf' via tools/dxf_holes.py. That drawing
// is 1:1, its rear is +X in DXF units, and the switch/charger cluster is at the rear.

$fn = $preview ? 32 : 64;
eps = 0.01;

// ---------------------------------------------------------------- printer / PETG
bed = [195, 175, 175];
bed_margin = 10;           // keep every part 1 cm inside the bed on all sides
bed_use = [bed[0] - 2 * bed_margin, bed[1] - 2 * bed_margin, bed[2] - bed_margin];   // 175 × 155 × 165
fit = 0.25;            // PETG sliding clearance
wall = 2.4;            // 3 perimeters at 0.4
skin = 3.0;            // shell panel thickness (in-plane)

// ---------------------------------------------------------------- magnets
mag_d = 10;  mag_h = 2;
mag_pocket_d = 10.25;  // CA-glued
mag_pocket_h = 2.2;
mag_boss_d = 15;

// ---------------------------------------------------------------- fasteners
m3_clear = 3.4;   m3_tap = 2.8;   m3_nut_af = 5.5 + 0.3;  m3_nut_h = 2.4 + 0.2;
m3_head_d = 5.8;  m3_head_h = 3.1;
m25_clear = 2.9;  m25_nut_af = 5.0 + 0.3; m25_nut_h = 2.0 + 0.2;
m2_clear = 2.4;
pin_d = 3.0;      // alignment pins: printed pegs Ø3, sockets Ø3+fit

// ---------------------------------------------------------------- UGV02 deck (DXF)
deck_len = 243.2;          // top plate incl. end caps (X)
deck_w   = 120;            // top plate width (Y), plate top z = 0
deck_m3_holes = [for (x = [-67.42, 67.41], y = [-67.42, 67.41]) [x, y]];   // Ø3.2
deck_m5_grid  = [for (x = [-63.20, 66.03], y = [-33.68, 33.67]) [x, y]];   // Ø5.5
deck_pi_grid  = [for (x = [-29.38, 28.62], y = [-24.50, 24.50]) [x, y]];   // Ø5.6 (58×49)
deck_nano_grid= [for (x = [-21.0, 37.0],  y = [-43.0, 43.0])   [x, y]];   // Ø2.05 (58×86)
deck_rail_bolts = [[21, 101.5], [-47, 101.5], [21, -101.5], [-47, -101.5]]; // Ø5.5

// Rear I/O cluster on the stock deck (relocated to the shell rear I/O plate)
deck_io_x = -50.31;
deck_io = [ // [y, panel hole Ø, label]
    [  0.00, 12.2, "rover power switch"],
    [-15.24,  8.2, "DC charge port"],
    [-31.26,  9.5, "rover antenna"],
    [ 18.30,  8.0, "aux 1"],
    [ 31.26,  8.0, "aux 2"],
];
deck_oled_x = -76.13; deck_oled_holes_dy = 40;   // stock 0.91" OLED, 2 screws 40 apart

// Side rails: 20 (Y) × 10 (Z) extrusion, top slot opening 6.2 (20-series) → M3 drop-in T-nuts
rail_y = 101.5;        // rail centreline |Y|
rail_w = 20;  rail_h = 10;  rail_len = 144;   // X −72..72
rail_slot = 6.2;
rail_top = rail_h;     // z of rail top (rails sit on the deck plate plane)

// Wheel/track envelope (keep shell clear)
track_halfwidth = 115.2;
overall_len = 252.45;

// ---------------------------------------------------------------- stack heights
floor_z0 = rail_top;       // floor halves rest on the rail tops (z 10)
floor_t  = 4;
floor_top = floor_z0 + floor_t;   // 14
mezz_top = 64;             // top of TX2 support towers (PCB at z 72)
tx2_standoff = 8;          // printed boss between tower top and PCB underside
pcb_t = 1.6;
lip_h = 6;  lip_w = 3.5;   // lip on the floor perimeter; panel skins sit outside it
hook_w = 22;  hook_h = 3.2; hook_reach = 2.5;   // panel bottom tongues through windows in the lip (tilt-in hooks)
hex_lighten = false;       // hex lightening holes in the floor plates and shell panels; off by default: with 3 mm walls the extra hole perimeters make prints slower (see README)
hex_af = 12;  hex_web = 3;  hex_border = 7;   // hex across-flats, web between hexes, solid border at edges/features
with_kinect = false;       // true: front panel gets the Kinect chin slot (print panel_front_kinect + kinect_bracket)

// ---------------------------------------------------------------- shell outline
// Chosen style (rev 2): the "current" box body with the "flare" nose and a
// large flat nose face, lowered 20 mm. The body is built by body_planes() in
// lib/styles.scad from the profile below; shell_planes() wraps it.
// Profile half-widths must shrink faster as z rises (convex).
sh_base_z   = floor_top;
sh_base_w   = 96;          // half-width at the bottom edge (lower facet tucks in)
sh_chine_z  = 76;          // widest line, just above the TX2 PCB (z 72) for its left-edge plugs
sh_chine_w  = 101;
sh_wall_top_z = 88;        // top of the near-vertical wall, start of the shoulder
sh_wall_top_w = 100.4;
sh_mid_z    = 116;         // second shoulder break
sh_mid_w    = 84;
sh_top_z    = 140;         // plateau height
sh_top_w    = 44;          // plateau half-width
sh_nose_x   = 152;         // chevron apex X (cut back by the flat face)
sh_nose_sweep = 34;        // chevron sweep (deg from the Y axis)
sh_nose_z   = 76;          // nose chin line (just above the TX2 PCB so the facets clear its front corners and the DC plug)
sh_nose_glacis = 34;       // upper nose facets (deg from vertical)
sh_nose_undercut = 8;      // lower nose facets (deg from vertical); steep so the front TX2 towers clear
sh_nose_flat = 32;         // depth of the flat nose face cut off the apex (larger = bigger face)
sh_nose_flat_rake = 12;    // flat face lean-back (deg from vertical)
sh_tail_x   = -118;        // rear wall X
sh_tail_wall_top_z = 82;   // top of the vertical rear wall (I/O bulkhead area)
sh_tail_rake = 16;         // tail facet above it (deg from vertical)
sh_tail_chamfer = [56, 30];// rear plan-view chamfer: starts at |Y| = 56 on the rear wall, runs 30 forward

function shell_body() = [
    ["prof", [[sh_base_z, sh_base_w], [sh_chine_z, sh_chine_w], [sh_wall_top_z, sh_wall_top_w],
              [sh_mid_z, sh_mid_w], [sh_top_z, sh_top_w]]],
    ["nose_x", sh_nose_x], ["sweep", sh_nose_sweep], ["nose_z", sh_nose_z],
    ["glacis", sh_nose_glacis], ["undercut", sh_nose_undercut],
    ["nose_flat", sh_nose_flat], ["flat_rake", sh_nose_flat_rake],
    ["tail_x", sh_tail_x], ["tail_z", sh_tail_wall_top_z], ["tail_rake", sh_tail_rake],
    ["tail_cham", sh_tail_chamfer]];

// Panel split. Every part must fit the bed:
//   front: X 18..132, Y ±95, Z 14..140    left/right: X -103..86, Y 0..95
seam_front_x = 87;         // front panel below the canopy seam
seam_front_top_x = 8;      // front "canopy" reaches back to here...
seam_front_top_z = 100;    // ...above this height
seam_rear_x = -103;
seam_mid_x = 30;           // side panels split here (clear of both speaker grilles)
rib_t = 3;  rib_depth = 6; // seam ribs inside the skin
seam_boss_d = 16;  seam_boss_t = 4;

// ---------------------------------------------------------------- explode
explode = 0;               // 0 assembled, 1 fully exploded (override from CLI: -D explode=1)
