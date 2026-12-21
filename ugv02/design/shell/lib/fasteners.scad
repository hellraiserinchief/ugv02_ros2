// Fastener cutters. Every module is a NEGATIVE (difference() it away).
// The nut pockets are hex prisms sized for PETG with a 0.3 mm allowance.

module hex(af, h) { cylinder(d = af / cos(30), h = h, $fn = 6); }

// M3 through a plate whose underside is at p[2], with a hex nut pocket underneath
module nut_from_below(p, h = 4) {
    translate([p[0], p[1], p[2] - 1]) cylinder(d = m3_clear, h = h + 2);
    translate([p[0], p[1], p[2] - eps]) hex(m3_nut_af, m3_nut_h);
}
// M3 through a plate of thickness t from z0, with the nut sunk flush in its top face
module nut_from_above(p, z0, t) translate([p[0], p[1], z0 - 1]) {
    cylinder(d = m3_clear, h = t + 2);
    translate([0, 0, t + 1 - m3_nut_h]) hex(m3_nut_af, m3_nut_h + 1);
}
// M3 bolt with a side-entry nut pocket at its centre, the slot opening toward +X
// (rotate to aim it); the bolt runs from -below to +above
module side_nut_trap(below = 20, above = 11) {
    translate([0, 0, -below]) cylinder(d = m3_clear, h = below + above);
    hex(m3_nut_af, m3_nut_h);
    translate([0, -m3_nut_af / 2, 0]) cube([10, m3_nut_af, m3_nut_h]);
}
