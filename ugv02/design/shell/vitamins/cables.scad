// Cable runs, drawn as thin tubes through waypoints (deck frame). They aren't
// printed; they document the intended routing and show up in the renders.
//
//   red     battery / switched power        blue    USB
//   yellow  low-voltage signals (I²C, buttons, fan)
//   green   audio                           purple  SATA
//   orange  rover wiring relocated from the deck (switch, charge, OLED, antenna)
//   gold    RF coax pigtails
//
// "raceway" = the 10 mm gap between the deck plate (z 0) and the floor (z 10),
// reached through the floor pass-holes.

C_PWR = [0.85, 0.1, 0.1]; C_USB = [0.15, 0.35, 0.95]; C_SIG = [0.95, 0.8, 0.1];
C_AUD = [0.1, 0.75, 0.3];  C_SATA = [0.6, 0.2, 0.8];  C_ROV = [1, 0.5, 0.05]; C_RF = [0.85, 0.7, 0.2];

// floor pass-holes into the raceway: [x, y, w(x), h(y)]; sized so a USB-A,
// barrel or JST plug passes through, not just the bare cable
floor_passes = [
    [(floor_wire_hole[0][0] + floor_wire_hole[0][1]) / 2, 0, floor_wire_hole[0][1] - floor_wire_hole[0][0], 56],   // rear: behind the battery, against the deck display cut-out (deck I/O wiring, power)
    [63, 40, 14, 12],     // nose-left (behind the front-left TX2 tower, clear of the screw at [80, 30]): power up to the buck converter
    [62, 56, 16, 14],     // left: left speaker lead from the amp (clear of the front-left deck spacer at X 47)
    [-80, -60, 18, 16],   // right-rear: amp → left speaker via the raceway
];

// [name, colour, diameter, waypoints, note]
// Rev 2 layout: TX2 PCB at z 72, I/O edge on the left (Y ≈ 81). Battery left of centre,
// SSD on the battery hoops, hub flat on the right floor (A ports −Y, input +Y), amp on the
// hub lid, lidar on a hat at the rear of the lid, Kinect bar across the nose (optional).
cables = [
    ["battery barrel + balance leads → parked at the left-rear corner (12 cm)", C_PWR, 5,
        [[-84, 22.5, 60], [-92, 45, 62], [-93, 58, 46]],
        "under the TX2 board's rear edge, zip-tied to the floor by the left wall: lift panel_lower_l (the charge door) to charge"],
    ["barrel junction → fuse → INA219 shunt → LVD → E-stop (NC) → TX2 DC jack", C_PWR, 5,
        [[-93, 61, 14], [-94, 50, 20], [-94, 30, 62], [-70, 89, 92], [60, 90, 92], [estop_c[0] - 4, estop_c[1] + 12, estop_c[2] - 44],
         [70, 70, 86], [73.5, 89, 80]],
        "5.5×2.5 DIY 90° (solder-type) barrel plug at the TX2 (left edge). Fuse + XT60 at the battery."],
    ["switched power → buck (nose) via raceway", C_PWR, 5,
        [[estop_c[0] + 4, estop_c[1] + 12, estop_c[2] - 44], [94, 36, 70], [94, 30, 40], [86, 25, 22]],
        "from the E-stop block straight down the nose, ahead of the TX2 board"],
    ["buck 5 V → hub DC in", C_PWR, 3.5, [[86, -25, 22], [70, -26, 24], [40, -26, 24]], "the hub's input face is +Y"],
    ["buck 5 V → amp (hub lid)", C_PWR, 3, [[86, -25, 22], [64, -40, 44], [56, -51, 44]], ""],
    ["buck 5 V → Kinect (+ 3.3 V / 1.8 V regulators on its bracket)", C_PWR, 3, [[86, 25, 22], [100, 30, 40], [104, 40, 52]],
        "the stripped Kinect board needs 5 V, 3.3 V and 1.8 V; small LDO/buck boards sit on the bracket shelf"],
    ["TX2 USB3 → hub USB-B in", C_USB, 5,
        [[15.5, 89, 78], [15, 90, 60], [10, 60, 30], [20, -10, 22], [30, -26, 22]], "DIY 90° USB-A plug, wire down; down past the battery's front"],
    ["hub → RPLidar (hat)", C_USB, 4.5,
        [[10, -75, 24], [-40, -80, 40], [-92, -30, 60], [-92, 0, 100], [-82, 20, 118], [-82, 20, 128]],
        "up behind the TX2 rear edge (ahead of the beam) and through the slot in the lid into the hat; plug from below. Leave a service loop: it lifts off with the lid"],
    ["TX2 micro-USB OTG → ESP32 driver board (under the deck)", C_USB, 4.5,
        [[34, 89, 77], [34, 93, 40], [60, 60, 20], [60, 56, 5], [40, 0, 5], [40, 0, -8]],
        "OTG port on the TX2's left edge; down the left wall, through the left pass-hole, along the raceway and the driver-board access hole"],
    ["hub → Kinect USB", C_USB, 4.5, [[50, -75, 24], [80, -70, 30], [100, -40, 50], [104, -40, 56]], ""],
    ["hub → ReSpeaker (lid)", C_USB, 4.5,
        [[40, -75, 24], [30, -70, 60], [20, -50, 100], [19, -40, 122], [19, -40, 128]],
        "DIY 90° micro-USB at the board's right edge, through the slot in the lid (ahead of the TX2 heatsink); leave a ~15 cm service loop (it lifts off with the lid)"],
    ["ReSpeaker 3.5 mm out → amp (hub lid)", C_AUD, 3.5,
        [[5, -40, 128], [5, -40, 122], [10, -60, 100], [50, -60, 60], [56, -51, 44]], "90° 3.5 mm plug (DIY or solder-type), same slot; service loop as above"],
    ["buck 5 V + TX2 GPIO (via level shifter) → status light bar (face)", C_SIG, 3,
        [[86, -25, 22], [100, -30, 40], [108, -30, 60], [110, -30, 63]], "WS2812B strip in the light bar's channel; 5 V, GND and one data line"],
    ["amp → right speaker", C_AUD, 2.5, [[46, -51, 44], [0, -70, 46], [-45, -84, 48]], ""],
    ["amp → left speaker (raceway)", C_AUD, 2.5,
        [[46, -51, 42], [-70, -70, 30], [-80, -60, 5], [60, 56, 5], [60, 56, 20], [0, 80, 40], [-10, 84, 48]], ""],
    ["SSD → TX2 SATA", C_SATA, 6,
        [[-57.5, 22.5, 66], [-70, 50, 66], [-80, 84, 70], [-60, 84, 80]],
        "carrier SATA port position not confirmed; round the carrier's left-rear corner"],
    ["TX2 J21 → 40 mm fan (5 V)", C_SIG, 2.5, [[33, -86, 80], [55, -70, 84], [60, -49, 92]], "or the hub's 5 V"],
    ["TX2 J21 3.3 V + I²C → INA219 (on the battery line, rear)", C_SIG, 2.5,
        [[-84, -88, 88], [-96, -46, 84], [-100, 10, 70], [-96, 30, 64]], "same 4 wires as the OLED, in parallel (INA219 0x40, OLED 0x3C)"],
    ["TX2 J21 I²C → TX2 OLED (rear)", C_SIG, 2.5,
        [[33, -86, 80], [0, -90, 84], [-84, -90, 88], [-96, -46, 84], [-100, -20, 70], [-108, 22, 64], [-112, 22, 58]], ""],
    ["TX2 power button (rear) → S4", C_SIG, 2.5,
        [[-30.6, -82, 80], [-60, -90, 84], [-96, -60, 80], [-108, -14, 40], [-112, -14, 30]], "in parallel with S4"],
    ["rover switch / charge / OLED / antenna (relocated)", C_ROV, 5,
        [[deck_io_x, 0, -10], [deck_io_x, 0, 5], [-104, 0, 5], [-104, 0, 25], [-112, 0, 40]], "~10 cm extension for the OLED"],
    ["TX2 Wi-Fi pigtails (×2)", C_RF, 3,
        [[52, 86, 82], [-60, 90, 84], [-96, 60, 80], [-104, 50, 40], [-112, 58, 26]], "RP-SMA, ~30 cm; the second one crosses to the right bulkhead hole"],
];

module cable(pts, d) {
    for (i = [0 : len(pts) - 2]) hull() {
        translate(pts[i]) sphere(d = d, $fn = 8);
        translate(pts[i + 1]) sphere(d = d, $fn = 8);
    }
}
function _at(s, t, i) = len([for (k = [0 : len(t) - 1]) if (s[i + k] != t[k]) 1]) == 0;
function contains(s, t) = len([for (i = [0 : max(0, len(s) - len(t))]) if (_at(s, t, i)) 1]) > 0;
module cables_all() {
    for (c = cables) if (with_kinect || !contains(c[0], "Kinect")) color(c[1]) cable(c[3], c[2]);
}

module pam8403() { color([0.1, 0.3, 0.6]) translate([-12.5, -10, 0]) cube([25, 20, 5]); }
