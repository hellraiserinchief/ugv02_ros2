// Simple bought-in parts. Each one is modelled at its origin; the module
// comment says where that origin sits.

// LiFePO4 pack lying flat. User spec is 75 h × 155 w × 45 d; lying flat its
// footprint is 155 × 75 and it stands 45 tall. Origin: bottom centre.
batt_dims = [155, 75, 45];
// ProRange 12.8 V 6000 mAh LiFePO4 4S, NO BMS (the "protected" label is wrong).
// Three ~12 cm leads leave the top face at the middle of one short edge, which
// faces the rear (−X): a female barrel socket (robot power, and the charge lead),
// the 5-pin JST-XH balance lead, and the red main connector. Charged on an iMax
// B6 mini via barrel + balance.
module lifepo4() {
    color([0.2, 0.35, 0.6]) translate([-batt_dims[0] / 2, -batt_dims[1] / 2, 0]) cube(batt_dims);
    color([0.1, 0.1, 0.1]) translate([-batt_dims[0] / 2 + 2, -6, batt_dims[2]]) cube([8, 12, 5]);   // lead exit
}

// Charge leads parked in the left-rear corner (zip-tied to the floor): the barrel
// junction (battery socket + robot harness plug) and the JST-XH balance plug.
charge_park = [-98, 55, floor_top];    // standing up between the rear corner chamfer and the TX2 rear-left tower (x −86.7)
module charge_leads_parked() {
    translate(charge_park) {
        color([0.1, 0.1, 0.1]) cube([11, 11, 30]);                  // barrel socket + plug, mated, standing up
        color("white") translate([1, 12, 0]) cube([6, 6, 15]);      // balance plug, standing up beside it
    }
}

// 2.5" SATA SSD (SFF-8201): 100 × 69.85 × 7. Bottom M3 holes are 14 and 90.6
// from the connector end and 61.72 apart. Origin: bottom centre, connector at −X.
ssd_dims = [100, 69.85, 7];
ssd_holes = [for (x = [14, 90.6], y = [-61.72 / 2, 61.72 / 2]) [x - 50, y]];
module ssd() {
    color([0.15, 0.15, 0.17]) translate([-50, -ssd_dims[1] / 2, 0]) cube(ssd_dims);
}

// 50 mm full-range driver: square frame 53 × 53 with 4 holes on a 44.5 square,
// Ø48 cone, 28 deep behind the flange. Origin: flange face centre, cone facing +Z.
spk_frame = 53; spk_hole_sq = 44.5; spk_depth = 25; spk_cone = 48;   // depth measured: 25 mm
module speaker50() {
    color([0.1, 0.1, 0.1]) {
        translate([-spk_frame / 2, -spk_frame / 2, -2]) cube([spk_frame, spk_frame, 2]);
        translate([0, 0, -spk_depth]) cylinder(d1 = 30, d2 = 44, h = spk_depth - 2);
    }
}

// 40 × 40 × 10 fan, holes 32 apart. Origin: centre, air flows toward +Z.
module fan40() {
    color([0.12, 0.12, 0.12]) difference() {
        translate([-20, -20, 0]) cube([40, 40, 10]);
        translate([0, 0, -1]) cylinder(d = 37, h = 12);
    }
}
fan40_holes = [for (x = [-16, 16], y = [-16, 16]) [x, y]];

// 22 mm E-stop: Ø40 mushroom head, 30 above the panel, ~50 body below.
// Origin: panel outer face, +Z outward.
estop_hole = 22.5;
estop_body = [32, 35, 35];   // measured: contact box X × Y × depth below the bushing (one NC block)
module estop22() {
    color("red") translate([0, 0, 8]) cylinder(d = 40, h = 22);
    color("yellow") cylinder(d = 32, h = 8);
    color("silver") translate([0, 0, -6]) cylinder(d = 22, h = 6);              // threaded bushing
    color([0.2, 0.2, 0.2]) translate([-estop_body[0] / 2, -estop_body[1] / 2, -6 - estop_body[2]]) cube(estop_body);
}

// 12 mm momentary panel button (TX2 power). Origin: panel outer face. EST: Ø14 bezel,
// Ø12 threaded body ~22 deep, Ø15 nut behind the 4 mm plate
btn12_hole = 12.2;
module button12() {
    color("silver") { cylinder(d = 14, h = 2); translate([0, 0, -22]) cylinder(d = 12, h = 22); translate([0, 0, -4 - 3]) cylinder(d = 15, h = 3); }
}

// RP-SMA bulkhead (1/4-36 UNS thread)
rpsma_hole = 6.6;
// Swivel whip antenna, folded upward. Origin: panel outer face, +Z outward
// along the bulkhead axis; the whip is folded upward (local +X once mounted on the rear wall).
module rpsma(len = 105, lean = 0) {   // lean: whip tilt toward local ±Y (deg)
    color("gold") { cylinder(d = 6.3, h = 9); translate([0, 0, -12]) cylinder(d = 6.3, h = 12); }
    color([0.1, 0.1, 0.1]) translate([0, 0, 14]) { sphere(d = 10); rotate([0, 0, lean]) rotate([0, 90, 0]) cylinder(d = 9, h = len); }
}

// 0.96"/1.3" I²C OLED module: PCB 27.3 × 27.8 (0.96") with holes on a 23.3 × 23.8
// pattern; visible area 22 × 11 for the 0.96" and 30 × 15 for the 1.3".
// Origin: PCB front centre, glass facing +Z.
// TX2 status OLED: 1.3" I²C module, holes 30 × 27.5 (measured); PCB EST 35.5 × 33.5,
// active area ≈ 29.4 × 14.7 (centred: check yours, some glasses sit off-centre)
oled_pcb = [35.5, 33.5]; oled_holes = [30, 27.5]; oled_window = [30.5, 15.5];
// Rover's own 0.91" OLED (Waveshare): board 46 × 14, holes 40 apart (both measured)
oled091_pcb = [46, 14]; oled091_window = [26, 8];
module oled091() color([0, 0.3, 0.6]) translate([-oled091_pcb[0] / 2, -oled091_pcb[1] / 2, -1.6]) cube([oled091_pcb[0], oled091_pcb[1], 1.6]);
module oled130() {
    color([0, 0.3, 0.6]) translate([-oled_pcb[0] / 2, -oled_pcb[1] / 2, -1.6]) cube([oled_pcb[0], oled_pcb[1], 1.6]);
    color("black") translate([-15, -7.5, 0]) cube([30, 15, 1.5]);
}

// Buck converter (XL4015-sized board): 51 × 26 × 14
module buck() { color([0.1, 0.4, 0.15]) translate([-25.5, -13, 0]) cube([51, 26, 14]); }
