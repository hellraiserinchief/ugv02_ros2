// 1:1 paper templates: 2D slices through the real part geometry, for printing at
// 100 % and laying the real hardware on top to check sizes and hole positions.
//
//   ./render.sh templates        → templates/<name>.dxf and .svg (git-ignored)
//   openscad -D 'template="lidar_well"' -o lidar_well.dxf templates.scad
//
// Each template carries a 50 mm scale bar: measure it after printing.

include <common.scad>   // shared include list: keep it in one place

template = "lidar_well";
// Each template: [name, printed parts it checks, what to lay on it]. The order sets the
// T01, T02… numbers in the PDF, so add new templates at the end. make_pdfs.py and
// render.sh read this table.
TEMPLATE_INFO = [
    ["deck",        "UGV02 rover (reference)",                 "lay on the UGV02 deck: outline, every hole, side-rail lines"],
    ["floor_left",  "floor_left_r + floor_left_f",             "rail bolts, deck feet, pass-holes, access hole"],
    ["floor_right", "floor_right_r + floor_right_f",           "rail bolts, deck feet, pass-holes, access hole"],
    ["tx2_towers",  "floor_* towers",                          "lay the TX2 carrier on the outline: its 4 holes on the towers"],
    ["ssd_hoops",   "battery_hoop ×2",                         "lay the SSD on the outline: its 4 bottom holes on the crosses"],
    ["lidar_well",  "lidar_well",                              "lay the RPLidar A1, head on the circle: 4 holes + motor boss"],
    ["respeaker",   "respeaker_cover + panel_front_l pod",     "ReSpeaker board outline + 3 holes; cover footprint"],
    ["speaker",     "speaker_pod_left/right, speaker_cup ×2",  "50 mm driver cut-out and 44.5 mm screw square"],
    ["fan",         "fan_bracket",                             "40 mm fan holes (32 mm apart)"],
    ["bulkhead",    "rear_tower",                              "rear I/O from behind: switch, DC port, button, OLEDs, antennas"],
];
TEMPLATES = [for (r = TEMPLATE_INFO) r[0]];
show_scan = false;
line = 0.4;   // thin outline width for reference shapes

module label(t, at, size = 4) translate(at) text(t, size = size, font = "Liberation Sans:style=Bold");
module scale_bar(at) translate(at) {
    square([50, 2]);
    for (x = [0 : 10 : 50]) translate([x, 0]) square([0.5, x % 50 == 0 ? 6 : 4]);
    translate([0, -6]) text("50 mm: check after printing", size = 3, font = "Liberation Sans");
}
module ring2d(d) difference() { circle(d = d + line); circle(d = d - line); }
module outline2d() difference() { offset(delta = line / 2) children(); offset(delta = -line / 2) children(); }
// first child = the slice, second = reference lines; lines show as cuts on solid areas and as lines elsewhere
module xor2d() { difference() { children(0); children(1); } difference() { children(1); children(0); } }

// slice of a 3D part at height z (deck frame)
module zslice(z) projection(cut = true) translate([0, 0, -z]) children();
// slice of a 3D part at x = c, seen from behind the rover (horizontal = −Y, vertical = Z)
module xslice(c) rotate(90) projection(cut = true) rotate([0, 90, 0]) translate([-c, 0, 0]) children();

module tpl(name) {
    if (name == "deck") {
        // the UGV02 top plate with its holes, plus the side-rail lines (rails sit at Y ±101.5)
        difference() { offset(r = 3) offset(delta = -3) square([deck_len, deck_w], center = true); ugv02_deck_holes(); }
        for (s = [-1, 1]) translate([-rail_len / 2, s * rail_y - rail_w / 2]) outline2d() square([rail_len, rail_w]);
        for (p = deck_rail_bolts) translate(p) ring2d(5.5);
        label("UGV02 deck (top view, +X forward)", [-110, 112]);
        scale_bar([-120, -125]);
    }
    if (name == "floor_left" || name == "floor_right") {
        s = name == "floor_left" ? 1 : -1;
        zslice(floor_z0 + 3) floor_half(s);           // through the plate, above the nut pockets
        label(str(name, " (top view, +X forward)"), [-105, s > 0 ? 120 : -128]);
        scale_bar([-105, s > 0 ? -15 : 10]);
    }
    if (name == "tx2_towers") {
        xor2d() {
            zslice(tx2_pcb_z - 1) { floor_half(1); floor_half(-1); }   // tower tops under the TX2 PCB
            union() {
                translate([tx2_cx - tx2_board / 2, tx2_cy - tx2_board / 2]) outline2d() square(tx2_board);
                for (h = tx2_holes) translate(h) ring2d(3.95);   // the carrier's own Ø3.95 holes
            }
        }
        label("TX2 towers: lay the carrier on the outline", [-85, 92]);
        scale_bar([-85, -100]);
    }
    if (name == "ssd_hoops") {
        xor2d() {
            zslice(hoop_top - 1.5) for (x = hoop_xs) translate([x, 0, 0]) battery_hoop();
            union() {
                translate([ssd_c[0], ssd_c[1]]) outline2d() square([ssd_dims[0], ssd_dims[1]], center = true);
                for (h = ssd_holes) translate([ssd_c[0] + h[0], ssd_c[1] + h[1]]) { square([6, line], center = true); square([line, 6], center = true); }
            }
        }
        label("SSD on the battery hoops", [-60, 64]);
        scale_bar([-60, -40]);
    }
    if (name == "lidar_well") {
        xor2d() {
            zslice(well_floor[0] + 1.5) lidar_well();
            translate([lidar_xc, 0]) { ring2d(lidar_head_d); square([8, line], center = true); square([line, 8], center = true); }
        }
        label("Lidar well floor: lay the A1 on it, head on the circle", [-150, 50]);
        scale_bar([-150, -58]);
    }
    if (name == "respeaker") {
        // board as modelled (compare with the real one), and the cover's footprint
        difference() { circle(d = rs_d + line); circle(d = rs_d - line); }
        for (h = rs_holes) translate(h) ring2d(2.4);
        translate([95, 0]) projection(cut = true) translate([0, 0, -0.5]) respeaker_cover_local();
        label("ReSpeaker board (rs_d, rs_holes)", [-38, 42]);
        label("cover footprint", [62, 42]);
        scale_bar([-38, -48]);
    }
    if (name == "speaker") {
        // pod frame plate and back-cup flange, both in the speaker's own frame
        projection(cut = true) translate([0, 0, 1.5]) speaker_plate_local();
        translate([70, 0]) projection(cut = true) translate([0, 0, 4.5]) speaker_cup_local();
        label("speaker pod plate", [-28, 34]);
        label("back-cup flange", [42, 34]);
        scale_bar([-28, -42]);
    }
    if (name == "fan") {
        xslice(fan_c[0] + 6.5) fan_bracket();
        label("fan bracket plate (40 mm fan, holes 32 mm apart)", [10, 128]);
        scale_bar([10, 80]);
    }
    if (name == "bulkhead") {
        xslice(rt_x0 + bulk_t / 2) rear_tower();
        label("rear I/O bulkhead, seen from behind", [-52, 84]);
        scale_bar([-52, 4]);
    }
}

tpl(template);
