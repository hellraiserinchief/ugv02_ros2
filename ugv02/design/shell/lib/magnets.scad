// Ø10 × 2 neodymium magnet pockets (CA-glued, open face).
// The pocket opens toward +Z from z=0 (the mating face) downward into the part.
// mark = true adds a Ø1 dimple beside it (a polarity mark); the frame doesn't use
// it: its rule is per part type (frame magnets N out, panel magnets S out).
module magnet_pocket(mark = false) {
    translate([0, 0, -mag_pocket_h]) cylinder(d = mag_pocket_d, h = mag_pocket_h + eps);
    if (mark) translate([mag_pocket_d / 2 + 1.5, 0, -0.4]) cylinder(d = 1, h = 0.4 + eps);
}
