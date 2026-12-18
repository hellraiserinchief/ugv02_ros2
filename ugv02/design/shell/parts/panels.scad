// The four magnetic shell panels: front (nose + canopy), left, right, rear.
// Each one is shell skin ∩ region, plus seam ribs, base tabs, magnet pockets and
// its own cut-outs. Modelled in deck coordinates as assembled.

rs_c = [50, 0];                       // ReSpeaker centre on the canopy plateau
cam_hfov = 56;  cam_vfov = 36;        // camera window cone (deg); widen if the image vignettes
well_hole = [[well_x[0] - 1.5, well_x[1] + 1.5], [-well_y - 1.5, well_y + 1.5]];

// ---------------------------------------------------------------- cut-outs
module camera_window() {   // FOV pyramid from the lens forward, clipped at the PCB plane (the board blocks below it)
    L = 160; h = L * tan(cam_hfov / 2); v = L * tan(cam_vfov / 2);
    intersection() {
    translate([-RR, -RR, tx2_top_z + 10]) cube(2 * RR);
    translate(tx2_lens) polyhedron(
        points = [[0, 0, 0], [L, -h, -v], [L, h, -v], [L, h, v], [L, -h, v]],
        faces = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [1, 2, 3, 4]]);
    }
}
module fan_grille() {
    for (dz = [-15 : 6 : 15]) translate([fan_c[0] + 8, fan_c[1] - 17, fan_c[2] + dz - 1.6]) cube([60, 34, 3.2]);
}
module respeaker_cuts() {
    translate([rs_c[0], rs_c[1], sh_top_z - rs_pcb_t]) {
        cylinder(d = rs_d + 0.6, h = 10);
        for (s = [-1, 1]) translate([-4 - 1, s * 21.6 - 2, -10]) cube([22, 4, 20]);   // header pins
        translate([-rs_d / 2 - 2, -14, -10]) cube([16, 28, 20]);                        // USB + jack drop
        for (h = rs_holes) translate([h[0], h[1], -8]) cylinder(d = 1.7, h = 10);       // M2 self-tap
    }
}
module respeaker_bosses() {
    for (h = rs_holes) translate([rs_c[0] + h[0], rs_c[1] + h[1], sh_top_z - skin - 5]) cylinder(d = 6, h = 5 + eps);
}
module speaker_grille(s) {
    at_speaker(s) for (i = [-3 : 3], j = [-3 : 3]) {
        x = i * 6 + (j % 2 == 0 ? 0 : 3); y = j * 5.2;
        if (norm([x, y]) < 21) translate([x, y, -2]) cylinder(d = 4, h = 20, $fn = 6);
    }
}
module shoulder_vents(s) {   // slots through the upper shoulder above the TX2 heatsink
    for (x = [-48 : 8 : 28]) translate([x, s > 0 ? sh_top_w + 5 : -sh_top_w - 5 - 16, sh_mid_z]) cube([3.5, 16, 40]);
}
module rake_exhaust() {      // "platypus" slots in the tail rake
    for (z = [88 : 7 : 145], y = [[14, 40], [-54, -44]]) translate([sh_tail_x - 5, y[0], z]) cube([30, y[1] - y[0], 3]);
}
module estop_opening() {
    translate([sh_tail_x - 20, estop_c[1], estop_c[2]]) rotate([0, 90, 0]) cylinder(d = 46, h = estop_c[0] - 0.5 - (sh_tail_x - 20));
}
module bulkhead_window() {
    translate([sh_tail_x - 5, -bulk_y - fit, -1]) cube([20, 2 * (bulk_y + fit), bulk_z[1] + fit + 1]);
}
module mast_opening() {   // the sunken lidar well passes through the plateau here
    translate([well_hole[0][0], well_hole[1][0], well_floor[0] - 1])
        cube([well_hole[0][1] - well_hole[0][0], well_hole[1][1] - well_hole[1][0], 60]);
}
module kinect_slot() {    // the Kinect bar passes through the nose as a chin
    translate([kinect_c[0] - kinect_dims[0] / 2 - 4, -RR / 2, kinect_c[2] - 4]) cube([RR, RR, kinect_dims[2] + 6]);
}

// ---------------------------------------------------------------- panel
function panel_base(name) = name[0] == "f" ? "front" : name[0] == "l" ? "left"
    : (name[0] == "r" && name[1] == "i") ? "right" : "rear";

// ---------------------------------------------------------------- hex lightening (panels)
// For each facet, a hex prism grid runs along the axis that facet mostly faces (X, Y or Z),
// clipped to that facet's skin slab and kept `hex_border` away from its edges, the
// panel's seams and every feature.
function _dom(n) = abs(n[0]) >= abs(n[1]) && abs(n[0]) >= abs(n[2]) ? 0 : abs(n[1]) >= abs(n[2]) ? 1 : 2;
module _hex_prisms(axis) {
    if (axis == 2) linear_extrude(400, center = true) hex_grid_2d(-200, 200, -150, 150);
    else if (axis == 1) rotate([90, 0, 0]) linear_extrude(400, center = true) hex_grid_2d(-200, 200, -20, 220);
    else rotate([0, 90, 0]) rotate([0, 0, 90]) linear_extrude(400, center = true) hex_grid_2d(-150, 150, -220, 20);
}
module _facet_zone(i) {
    pl = shell_planes();
    intersection() {
        // neighbours within 20° of this facet count as the same face (no border between them)
        intersection_for (j = [0 : len(pl) - 1]) if (j != i)
            halfspace(pl[j], _dot(pl[j][0], pl[i][0]) > cos(20) ? -1 : hex_border);
        difference() { halfspace(pl[i], -1); halfspace(pl[i], skin + 1); }
    }
}
module hex_keepouts(name) {
    base = panel_base(name);
    for (s = seams, p = s[3]) if (seam_role(s, p, name) != 0) translate(p) sphere(r = seam_boss_d / 2 + 6);
    translate([rs_c[0], rs_c[1], sh_top_z - 30]) cylinder(d = rs_d + 16, h = 60);
    for (s = [-1, 1]) at_speaker(s) translate([0, 0, -20]) cylinder(d = 64, h = 60);
    translate([tx2_lens[0], -90, tx2_top_z]) cube([120, 120, 80]);                   // camera window
    translate([fan_c[0], fan_c[1] - 26, fan_c[2] - 24]) cube([120, 52, 48]);          // fan grille
    translate([sh_tail_x - 30, estop_c[1], estop_c[2]]) rotate([0, 90, 0]) cylinder(d = 60, h = 40);
    translate([well_hole[0][0] - hex_border, well_hole[1][0] - hex_border, well_floor[0] - 10])
        cube([well_hole[0][1] - well_hole[0][0] + 2 * hex_border, well_hole[1][1] - well_hole[1][0] + 2 * hex_border, 80]);
    translate([sh_tail_x - 10, -bulk_y - 8, -1]) cube([30, 2 * bulk_y + 16, bulk_z[1] + 8]);
    if (with_kinect || base == "front") translate([kinect_c[0] - kinect_dims[0] / 2 - 10, -RR / 2, kinect_c[2] - 10]) cube([RR, RR, kinect_dims[2] + 20]);
    translate([-RR, -RR, -RR]) cube([2 * RR, 2 * RR, RR + floor_top + lip_h + hex_border]);   // bottom edge / hooks
}
module panel_hex_cuts(name) {
    pl = shell_planes();
    difference() {
        intersection() {
            region(name, -hex_border);
            union() for (i = [1 : len(pl) - 1]) intersection() { _facet_zone(i); _hex_prisms(_dom(pl[i][0])); }
        }
        hex_keepouts(name);
    }
}

module panel(name, kinect = with_kinect) {
    base = panel_base(name);
    hook_tongues(hooks_for(name));
    difference() {
        union() {
            intersection() { shell_skin(); region(name); }
            // ribs above the lip
            intersection() {
                seam_features(name);
                translate([-RR, -RR, floor_top + lip_h + 0.5]) cube(2 * RR);
            }
            if (base == "front") intersection() { region(name); respeaker_bosses(); }
        }
        seam_pockets(name);
        // keep everything clear of the floor lip
        intersection() {
            difference() {
                polytope(shell_planes(), skin, keep = [0]);
                polytope(shell_planes(), skin + fit + lip_w + fit, keep = [0]);
            }
            translate([-RR, -RR, floor_top - 1]) cube([2 * RR, 2 * RR, lip_h + 1]);
        }
        if (base == "front") { camera_window(); fan_grille(); respeaker_cuts(); if (kinect) kinect_slot(); }
        if (base == "left" || base == "front") camera_window();
        if (base == "left")  { speaker_grille(1);  if (!hex_lighten) shoulder_vents(1);  mast_opening(); estop_opening(); }
        if (base == "right") { speaker_grille(-1); if (!hex_lighten) shoulder_vents(-1); mast_opening(); estop_opening(); }
        if (base == "rear")  { bulkhead_window(); estop_opening(); if (!hex_lighten) rake_exhaust(); mast_opening(); }
        if (hex_lighten) panel_hex_cuts(name);
    }
}
