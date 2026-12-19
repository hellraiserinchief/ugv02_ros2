// UGV02 F-117-style shell, top-level file.
//
//   openscad ugv02_shell.scad                              assembled view
//   openscad -D explode=1 ugv02_shell.scad                 exploded view
//   openscad -D 'part="panel_left"' -o x.stl ugv02_shell.scad   one part, print-oriented
//
// Parts: see PARTS below. render.sh exports every STL and the PNG views.

include <common.scad>   // shared include list: keep it in one place

part = "assembly";        // or one of PARTS
show_vitamins = true;
show_shell = true;
show_scan = true;
show_cables = true;       // coloured cable runs (see vitamins/cables.scad)         // translucent disc at the lidar scan plane
check = false;            // true: show only vitamin ∩ (structure ∪ panels) collisions
check_parts = false;      // true: show only structure ∩ panels (printed parts fighting each other)

PARTS = ["front_frame", "rear_tower", "battery_hoop",
         "speaker_pod_left", "speaker_pod_right", "speaker_cup",
         "respeaker_cover", "respeaker_mount", "fan_bracket", "lidar_well", "kinect_bracket",
         "splice_strap", "deck_spacer",
         "floor_left_r", "floor_left_f", "floor_right_r", "floor_right_f", "xsplice_strap",
         "former_front_l", "former_front_r", "former_rear_l", "former_rear_r",
         "longeron_l", "longeron_r", "top_plate",
         "panel_lower_l", "panel_lower_r", "panel_upper_l", "panel_upper_r", "tpu_strips",
         "panel_front_l", "panel_front_r", "panel_front_l_kinect", "panel_front_r_kinect",
         "panel_rear_l", "panel_rear_r"];
// panel_front_*_kinect and kinect_bracket are only for when the Kinect lite exists (with_kinect)
// quantity of each printed part
QTY = [["battery_hoop", 2], ["deck_spacer", 11], ["xsplice_strap", 2], ["speaker_cup", 2]];

C_SHELL = [0.22, 0.23, 0.25];
C_FRAME = [0.55, 0.57, 0.6];
C_ACCENT = [0.75, 0.42, 0.12];

function ex(v) = v * explode;

// ---------------------------------------------------------------- assembled poses
module structure_parts() {
    color(C_FRAME) {
        for (s = [-1, 1], pc = ["r", "f"]) translate(ex([pc == "f" ? 25 : -25, s * 40, 0])) render(convexity = 6) floor_piece(s, pc);
        for (s = [-1, 1]) translate(ex([0, s * 40, -12])) translate([0, s > 0 ? 0 : 0, 0]) render(convexity = 6) xsplice_strap(s);
        translate(ex([70, 0, 0])) render(convexity = 6) front_frame();
        translate(ex([0, 0, -12])) render(convexity = 6) splice_strap();
        translate(ex([-80, 0, 30])) render(convexity = 6) rear_tower();
        for (x = hoop_xs) translate(ex([0, 0, 45])) translate([x, 0, 0]) render(convexity = 6) battery_hoop();
        translate(ex([0, 90, 35])) render(convexity = 6) speaker_pod(1);
        translate(ex([0, -90, 35])) render(convexity = 6) speaker_pod(-1);
        translate(ex([0, 60, 35])) render(convexity = 6) speaker_cup(1);
        translate(ex([0, -60, 35])) render(convexity = 6) speaker_cup(-1);
        translate(ex([90, 0, 140])) render(convexity = 6) fan_bracket();
        for (p = concat(deck_feet, [for (y = [-40, 0, 40]) [floor_x[1] + 8, y]]))
            translate(ex([0, 0, -20])) translate([p[0], p[1], 0]) deck_spacer();
    }
    color(C_ACCENT) translate(ex([-80, 0, 260])) render(convexity = 6) lidar_well();
    if (with_kinect) color(C_ACCENT) translate(ex([120, 0, 0])) render(convexity = 6) kinect_bracket();
    color(C_ACCENT) translate(ex([200, 0, 320])) render(convexity = 6) respeaker_cover();
    color(C_ACCENT) translate(ex([200, 0, 240])) render(convexity = 6) respeaker_mount();
}

// exploded offsets per cap
function panel_ex(n) =
    n == "front_l" ? [190, 40, 170] : n == "front_r" ? [190, -40, 170]
  : n == "rear_l" ? [-190, 40, 150] : [-190, -40, 150];
module panels() {
    color(C_SHELL) {
        for (n = PANELS) translate(ex(panel_ex(n))) render(convexity = 6) panel(n);
        for (s = [-1, 1]) {
            translate(ex([0, s * 190, 0])) render(convexity = 6) flat_panel("lower", s);
            translate(ex([0, s * 170, 130])) render(convexity = 6) flat_panel("upper", s);
        }
        translate(ex([0, 0, 230])) render(convexity = 6) top_plate();
    }
}
module frame_parts() {
    color(C_FRAME) {
        for (s = [-1, 1]) {
            translate(ex([70, s * 30, 60])) render(convexity = 6) former_half("front", s);
            translate(ex([-70, s * 30, 60])) render(convexity = 6) former_half("rear", s);
            translate(ex([0, s * 120, 90])) render(convexity = 6) longeron(s);
        }
    }
}

module vitamins() {
    color([0.2, 0.21, 0.23]) render(convexity = 4) ugv02();
    translate(ex([0, 0, 75])) {
        translate([batt_c[0], batt_c[1], floor_top]) lifepo4();
        charge_leads_parked();
        translate(ex([0, 0, 40])) translate([ssd_c[0], ssd_c[1], hoop_top]) ssd();
    }
    translate(ex([0, -70, 30])) translate([hub_c[0], hub_c[1], floor_top]) rotate(180) usb_hub4u();   // A ports face −Y
    translate(ex([60, 0, 20])) translate([buck_c[0], buck_c[1], floor_top]) rotate(90) buck();
    for (s = [-1, 1]) translate(ex([0, s * 120, 35])) at_speaker(s) translate([0, 0, 2]) speaker50();
    translate(ex([0, 0, 120])) color([0.1, 0.42, 0.2]) render(convexity = 4) tx2_devkit();
    translate(ex([120, 0, 140])) translate([fan_c[0], fan_c[1], fan_c[2]]) rotate([0, -90, 0]) fan40();
    translate(ex([-80, 0, 330])) translate([lidar_xc, 0, lidar_mount_z]) rplidar_a1();
    if (with_kinect) translate(ex([190, 0, 40])) translate(kinect_c) kinect_lite();
    translate(ex([0, -70, 50])) translate(amp_on_hub) pam8403();
    if (show_cables && explode == 0 && !check) cables_all();
    translate(ex([200, 0, 260])) rs_frame() respeaker();
    translate(ex([-140, 0, 30])) {
        translate(estop_c) rotate([0, -90, 0]) estop22();
        for (it = io_items) translate([sh_tail_x, it[1], it[2]]) rotate([0, -90, 0]) {
            if (it[0] == "button") button16();
            // whips swivelled up and 15° outboard so they clear the lidar well's tail; tips stay below the scan plane
            if (it[0] == "rpsma") rpsma(105, sign(it[1]) * 15);
            if (it[0] == "sma") rpsma(80, sign(it[1]) * 15);
            if (it[0] == "oled096") translate([0, 0, -bulk_t - 1.6]) oled096();
        }
    }
}

// ---------------------------------------------------------------- print orientation
// lay a part on the outer face of profile facet k (side s): that face goes onto the bed
module on_face(k, s) {
    n = fnrm(k);
    phi = atan2(n[1], s * n[0]);              // the facet normal's angle in the YZ plane
    c = n * _seg(k)[0];                       // outer face: n·(u, v) = c
    translate([0, 0, c]) rotate([-90 - phi, 0, 0]) children();
}
module print_part(p) {
    if (p == "floor_left_r")  translate([0, 0, -floor_z0]) floor_piece(1, "r");
    if (p == "floor_left_f")  translate([0, 0, -floor_z0]) floor_piece(1, "f");
    if (p == "floor_right_r") translate([0, 0, -floor_z0]) floor_piece(-1, "r");
    if (p == "floor_right_f") translate([0, 0, -floor_z0]) floor_piece(-1, "f");
    if (p == "xsplice_strap") translate([0, 0, -(floor_z0 - 3)]) xsplice_strap();
    if (p == "front_frame") translate([0, 0, -floor_z0]) front_frame();
    if (p == "splice_strap") translate([0, 0, -(floor_z0 - 3)]) splice_strap();
    if (p == "deck_spacer") deck_spacer();
    if (p == "rear_tower")  translate([0, 0, -floor_top]) rear_tower();
    if (p == "battery_hoop") rotate([0, 90, 0]) translate([-hoop_w / 2, 0, 0]) battery_hoop();   // lies on its side
    if (p == "speaker_pod_left")  translate([0, 0, -floor_top]) speaker_pod(1);    // as installed: foot on the bed
    if (p == "speaker_pod_right") translate([0, 0, -floor_top]) speaker_pod(-1);
    // speaker cups print flange-down: undo at_speaker, then flip so the flange is on the bed
    if (p == "speaker_cup") translate([0, 0, 3 + (spk_depth - 1) + spk_cup_wall]) speaker_cup_local();   // x2, closed end on the bed
    if (p == "respeaker_mount") respeaker_mount_print();   // top face on the bed
    if (p == "respeaker_cover") translate([0, 0, rs_cover_h]) rotate([180, 0, 0]) respeaker_cover_local();   // top on the bed
    if (p == "fan_bracket") translate([0, 0, -(fan_c[0] + 5)]) rotate([0, -90, 0]) fan_bracket();   // fan plate flat on the bed
    if (p == "lidar_well") translate([0, 0, -well_floor[0]]) lidar_well();
    if (p == "kinect_bracket") translate([0, 0, kinect_c[2]]) rotate([180, 0, 0]) kinect_bracket();   // upside down: shelf on the bed
    // side front halves sit on their flat canopy-seam edge
    // side panels lie on their large outer lower facet: most bed contact, short bridges only
    side_bed_z = cos(spk_ang) * sh_base_w - sin(spk_ang) * sh_base_z;
    for (n = ["left_r", "left_f"])
        if (p == str("panel_", n)) translate([0, 0, side_bed_z]) rotate([-(90 - spk_ang), 0, 0]) panel(n, false);
    for (n = ["right_r", "right_f"])
        if (p == str("panel_", n)) translate([0, 0, side_bed_z]) rotate([90 - spk_ang, 0, 0]) panel(n, false);
    // front halves upside down, top on the bed (the ReSpeaker mount is a separate part now)
    for (k = [false, true]) {
        if (p == str("panel_front_l", k ? "_kinect" : "")) translate([0, 0, sh_top_z]) rotate([180, 0, 0]) panel("front_l", k);
        if (p == str("panel_front_r", k ? "_kinect" : "")) translate([0, 0, sh_top_z]) rotate([180, 0, 0]) panel("front_r", k);
    }

    // ---- frame + flat panels (parts/frame.scad)
    if (p == "former_front_l") translate([0, 0, -(prism_x[1] - seat_w)]) rotate([0, -90, 0]) former_half("front", 1);   // seat ring on the bed
    if (p == "former_front_r") translate([0, 0, -(prism_x[1] - seat_w)]) rotate([0, -90, 0]) former_half("front", -1);
    if (p == "former_rear_l") translate([0, 0, -(-prism_x[0] - seat_w)]) rotate([0, 90, 0]) former_half("rear", 1);
    if (p == "former_rear_r") translate([0, 0, -(-prism_x[0] - seat_w)]) rotate([0, 90, 0]) former_half("rear", -1);
    if (p == "longeron_l") on_face(1, 1) longeron(1);         // outer face down
    if (p == "longeron_r") on_face(1, -1) longeron(-1);
    if (p == "panel_lower_l") on_face(0, 1) flat_panel("lower", 1);
    if (p == "panel_lower_r") on_face(0, -1) flat_panel("lower", -1);
    if (p == "panel_upper_l") on_face(2, 1) flat_panel("upper", 1);
    if (p == "panel_upper_r") on_face(2, -1) flat_panel("upper", -1);
    if (p == "top_plate") translate([0, 0, sh_top_z]) rotate([180, 0, 0]) top_plate();   // outer face down
    if (p == "tpu_strips") tpu_strips();                                              // print in TPU
    for (n = ["rear_l", "rear_r"])   // upright: the rake is only 16° off vertical
        if (p == str("panel_", n)) translate([0, 0, -sh_base_z]) panel(n);
}

// ---------------------------------------------------------------- main
if (part == "assembly") {
    if (check) {
        intersection() { vitamins(); union() { structure_parts(); frame_parts(); panels(); } }
    } else if (check_parts) {   // printed parts fighting each other (frame ↔ structure ↔ panels)
        intersection() { structure_parts(); panels(); }
        intersection() { structure_parts(); frame_parts(); }
        intersection() { frame_parts(); panels(); }
        intersection() {   // frame parts against each other
            union() { for (s = [-1, 1]) { former_half("front", s); former_half("rear", s); } }
            union() { for (s = [-1, 1]) longeron(s); }
        }
    } else {
        if (show_vitamins) vitamins();
        structure_parts();
        frame_parts();
        if (show_shell) panels();
    }
} else print_part(part);
