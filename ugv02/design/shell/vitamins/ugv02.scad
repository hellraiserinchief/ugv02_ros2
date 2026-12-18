// UGV02 rover stub, simplified from the DXF/PDF (deck frame: z = 0 is the top plate).
// It's only used for the assembly view and clearance checks, never printed.

module ugv02_deck_holes() {
    for (p = deck_m3_holes)   translate(p) circle(d = 3.2);
    for (p = deck_m5_grid)    translate(p) circle(d = 5.5);
    for (p = deck_pi_grid)    translate(p) circle(d = 5.6);
    for (p = deck_nano_grid)  translate(p) circle(d = 2.05);
    for (p = deck_rail_bolts) translate(p) circle(d = 5.5);
    for (r = deck_io) translate([deck_io_x, r[0]]) circle(d = r[1]);
    for (s = [-1, 1]) translate([deck_oled_x, s * deck_oled_holes_dy / 2]) circle(d = 5.6);
}

module ugv02_rail() {
    color("silver") difference() {
        translate([-rail_len / 2, -rail_w / 2, 0]) cube([rail_len, rail_w, rail_h]);
        translate([-rail_len / 2 - 1, -rail_slot / 2, rail_h - 3]) cube([rail_len + 2, rail_slot, 4]);
        translate([-rail_len / 2 - 1, -rail_slot / 2, -1]) cube([rail_len + 2, rail_slot, 4]);
    }
}

module ugv02_wheel_set(side = 1) {
    // three wheels per side, Ø ~ 80, 50 wide, tops just under the rails
    color([0.15, 0.15, 0.15])
    for (x = [-88, 0, 88])
        translate([x, side * 90, -45]) rotate([90, 0, 0]) cylinder(d = 80, h = 50, center = true);
}

module ugv02() {
    // top plate
    color([0.85, 0.85, 0.88]) translate([0, 0, -2]) linear_extrude(2) difference() {
        offset(r = 3) offset(delta = -3) square([deck_len, deck_w], center = true);
        ugv02_deck_holes();
    }
    // body
    color([0.25, 0.27, 0.3]) translate([-deck_len / 2 + 6, -deck_w / 2, -60]) cube([deck_len - 12, deck_w, 58]);
    for (s = [-1, 1]) translate([0, s * rail_y, 0]) ugv02_rail();
    ugv02_wheel_set(1); ugv02_wheel_set(-1);
}
