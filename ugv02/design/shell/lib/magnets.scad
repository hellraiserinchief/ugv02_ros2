// Ø10 × 2 neodymium magnet pockets (CA-glued, open face).
// The pocket opens toward +Z from z=0 (the mating face) downward into the part.
// A Ø1 dimple beside it marks polarity: glue every "N" pocket with north out.

module magnet_pocket(polarity = "N") {
    translate([0, 0, -mag_pocket_h]) cylinder(d = mag_pocket_d, h = mag_pocket_h + eps);
    if (polarity == "N")
        translate([mag_pocket_d / 2 + 1.5, 0, -0.4]) cylinder(d = 1, h = 0.4 + eps);
}

// Solid boss that holds one pocket, with its mating face at z=0 and body below.
module magnet_boss(h = 6, d = mag_boss_d) {
    translate([0, 0, -h]) cylinder(d = d, h = h);
}

// Alignment peg (positive) and socket (negative), along +Z from z=0
module pin_peg(h = 4)    { cylinder(d = pin_d, h = h - 0.6); translate([0,0,h-0.6]) cylinder(d1 = pin_d, d2 = pin_d - 1, h = 0.6); }
module pin_socket(h = 4) { translate([0, 0, -h - 0.4]) cylinder(d = pin_d + fit * 2, h = h + 0.4 + eps); }
