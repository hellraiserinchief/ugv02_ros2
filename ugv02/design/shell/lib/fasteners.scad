// Fastener cutters. Every module is a NEGATIVE (difference() it away).
// The nut traps are hex pockets sized for PETG with a 0.3 mm allowance.

module hex(af, h) { cylinder(d = af / cos(30), h = h, $fn = 6); }

// M3 bolt going down -Z from z=0, with a head counterbore above.
// len = shank length below z=0.
module m3_bolt_hole(len = 20, head = 10) {
    translate([0, 0, -len]) cylinder(d = m3_clear, h = len + eps);
    cylinder(d = m3_head_d + 0.6, h = head);
}

// Captive M3 nut pocket at z..z+h, with the bolt clearance through it.
// side_entry = true opens a slot in +X so the nut slides in from the side.
module m3_nut_trap(depth = 0, through = 20, side_entry = false, rot = 0) {
    translate([0, 0, -through / 2]) cylinder(d = m3_clear, h = through);
    rotate([0, 0, rot]) translate([0, 0, depth]) {
        hex(m3_nut_af, m3_nut_h);
        if (side_entry)
            translate([0, -m3_nut_af / 2, 0]) cube([30, m3_nut_af, m3_nut_h]);
    }
}

module m25_nut_trap(depth = 0, through = 20) {
    translate([0, 0, -through / 2]) cylinder(d = m25_clear, h = through);
    translate([0, 0, depth]) hex(m25_nut_af, m25_nut_h);
}

// Horizontal teardrop hole along X for support-free printing in Z
module teardrop_x(d, len) {
    rotate([0, 90, 0]) linear_extrude(len, center = true)
        union() { circle(d = d); rotate(45) square(d / 2); }
}
