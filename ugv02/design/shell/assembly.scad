// Step-by-step assembly renders for assembly.md.
//
//   openscad -D step=5 -o renders/assembly/05.png assembly.scad     (render.sh assembly does all)
//
// Each step draws the parts fitted in earlier steps in their normal colours (printed
// parts grey), and this step's parts in orange, lifted along the way they go in, so it is
// obvious what is new and which way it moves. Bench steps draw only their sub-assembly.
// Positions are the same as vitamins() / structure_parts() in ugv02_shell.scad.

include <ugv02_shell.scad>
part = "none";            // keep ugv02_shell.scad's own top level quiet
show_scan = false;
explode = 0;
step = 1;
lift = 1;                 // 0: draw this step's parts in place (used by the access checks)
mode = "render";          // "none": define modules only (the access checks include this file)

C_OLD = [0.72, 0.72, 0.70];
C_NEW = [1.0, 0.45, 0.05];

// ---------------------------------------------------------------- groups (deck frame, as installed)
// printed parts each go through render(): the preview (OpenCSG) gives up on the raw CSG tree
module R() render(convexity = 6) children();
module g_floor()   { for (s = [-1, 1]) R() floor_half(s); R() splice_strap(); R() front_frame();
                     for (p = concat(deck_feet, ff_spacers)) translate([p[0], p[1], 0]) R() deck_spacer(); }
module g_tower()   { R() rear_tower(); R() io_plate(); }
module v_io()      { for (it = io_items) translate([sh_tail_x, it[1], it[2]]) rotate([0, -90, 0]) {
                         if (it[0] == "button12") button12();
                         if (it[0] == "rpsma") rpsma(105, sign(it[1]) * 15);
                         if (it[0] == "sma") rpsma(80, sign(it[1]) * 30);
                         if (it[0] == "oled130") translate([0, 0, -bulk_t - 1.6]) oled130();
                         if (it[0] == "oled091") translate([0, 0, -bulk_t - 1.6]) rotate(90) oled091();
                     } }
module g_pods()    { for (s = [-1, 1]) R() speaker_pod(s); }
module v_hub()     { translate([hub_c[0], hub_c[1], floor_top]) rotate(180) usb_hub4u(); translate(amp_on_hub) pam8403(); }
module g_hoops()   { for (x = hoop_xs) translate([x, 0, 0]) R() battery_hoop(); }
module v_ssd()     { translate([ssd_c[0], ssd_c[1], hoop_top]) ssd(); }
module v_batt()    { translate([batt_c[0], batt_c[1], floor_top]) lifepo4(); charge_leads_parked(); }
module g_cups()    { for (s = [-1, 1]) R() speaker_cup(s); }
module v_spk()     { for (s = [-1, 1]) at_speaker(s) translate([0, 0, 2]) speaker50(); }
module v_buck()    { translate([buck_c[0], buck_c[1], floor_top]) rotate(90) buck(); }
module g_fanbr()   { R() fan_bracket(); }
module v_fan()     { translate(fan_c) rotate([0, -90, 0]) fan40(); }
module v_tx2()     { color([0.1, 0.42, 0.2]) R() tx2_devkit(); }
module g_formers() { for (s = [-1, 1]) { R() former_half("front", s); R() former_half("rear", s); } }
module v_estop()   { translate(estop_c) estop22(); }
module g_longer()  { for (s = [-1, 1]) R() longeron(s); }
module g_lid()     { R() top_plate(); R() lidar_hat(); R() respeaker_mount(); R() respeaker_cover(); }
module v_lid()     { translate([lidar_xc, 0, lidar_mount_z]) rplidar_a1(); rs_frame() respeaker(); }
module g_panels()  { for (n = PANELS) R() panel(n); for (s = [-1, 1], k = ["lower", "upper"]) R() flat_panel(k, s); }
module v_chassis() { color([0.2, 0.21, 0.23]) R() ugv02(); }

// cables by name fragment (vitamins/cables.scad)
module cables_matching(keys) for (c = cables, k = keys) if (contains(c[0], k)) color(c[1]) cable(c[3], c[2]);

// ---------------------------------------------------------------- steps
// [id, title, camera (translate x,y,z, rot x,y,z, dist), first group index on the rover, bench?]
// group index: what is on the rover after that step (cumulative)
STEPS = [
    ["bench_floor",   "Floor sub-assembly (bench)",                       [0, 0, 0, 55, 0, 30, 0]],
    ["deck_prep",     "Deck prep: rover I/O freed, raceway cables laid",  [0, 0, 0, 62, 0, 215, 0]],
    ["floor_on",      "Floor onto the deck, rail bolts, tower nuts",      [0, 0, 0, 62, 0, 35, 0]],
    ["rear_tower",    "Rear tower and I/O plate",                         [0, 0, 0, 62, 0, 215, 0]],
    ["pods",          "Speaker pods (screws first, before the cups)",     [0, 0, 0, 55, 0, 60, 0]],
    ["hub",           "USB hub and amp",                                  [0, 0, 0, 55, 0, 300, 0]],
    ["bench_ssd",     "SSD onto the hoop bridges (bench)",                [0, 0, 0, 55, 0, 30, 0]],
    ["battery",       "Battery, hoops, BMS and charge leads",             [0, 0, 0, 62, 0, 35, 0]],
    ["speakers",      "Speakers and back cups",                           [0, 0, 0, 70, 0, 75, 0]],
    ["buck_power",    "Buck converter and the power chain",               [0, 0, 0, 55, 0, 40, 0]],
    ["rear_formers",  "Rear formers (before the TX2)",                    [0, 0, 0, 62, 0, 215, 0]],
    ["tx2",           "TX2 carrier",                                      [0, 0, 0, 62, 0, 35, 0]],
    ["fan",           "Fan bracket and fan",                              [0, 0, 0, 50, 0, 20, 0]],
    ["front_formers", "Front formers (right rolls in, left drops in)",    [0, 0, 0, 62, 0, 35, 0]],
    ["longerons",     "Longerons",                                        [0, 0, 0, 62, 0, 35, 0]],
    ["bench_lid",     "Lid unit (bench): lidar, hat, ReSpeaker",          [0, 0, 0, 55, 0, 35, 0]],
    ["lid_on",        "Lid unit onto the formers",                        [0, 0, 0, 62, 0, 35, 0]],
    ["estop",         "E-stop (last)",                                    [0, 0, 0, 50, 0, 30, 0]],
    ["panels_later",  "Later: nose caps, tail caps and panels",           [0, 0, 0, 62, 0, 35, 0]],
];
function step_id(n) = STEPS[n - 1][0];
CAM = STEPS[step - 1][2];
// render.sh assembly reads the id and camera from this line, and stops at the first step without one
if (step >= 1 && step <= len(STEPS)) echo(str("STEP=", step, " ID=", step_id(step), " CAM=", CAM));

// what each on-rover step adds; d = lift direction for the new parts
module rover_group(n) {
    if (n == 3)  { g_floor(); }
    if (n == 4)  { g_tower(); v_io(); }
    if (n == 5)  { g_pods(); }
    if (n == 6)  { v_hub(); }
    if (n == 8)  { v_batt(); g_hoops(); v_ssd(); }
    if (n == 9)  { g_cups(); v_spk(); }
    if (n == 10) { v_buck(); }
    if (n == 11) { for (s = [-1, 1]) R() former_half("rear", s); }
    if (n == 12) { v_tx2(); }
    if (n == 13) { g_fanbr(); v_fan(); }
    if (n == 14) { for (s = [-1, 1]) R() former_half("front", s); }
    if (n == 15) { g_longer(); }
    if (n == 17) { g_lid(); v_lid(); }
    if (n == 18) { v_estop(); }
    if (n == 19) { g_panels(); }
}
function lift_dir(n) =
    n == 9 ? [0, 0, 0] :          // speakers: drawn exploded along their own axes (speakers_exploded)
    n == 4 ? [-40, 0, 0] :        // I/O plate side: the tower and plate come in from behind
    n == 14 ? [0, 0, 40] : n == 13 ? [0, 0, 30] : n == 18 ? [0, 0, 50] : [0, 0, 60];
module printed_or_vitamin(c) color(c) children();   // vitamins keep their own colours (inner color() wins)

// everything on the rover after step n (cumulative), with the new step highlighted
module rover_upto(n, hi) {
    v_chassis();
    for (k = [3 : n]) {
        new = (k == n) && hi;
        translate(new && lift > 0 ? lift_dir(k) : [0, 0, 0])
            color(new ? C_NEW : C_OLD)
                if (k == 9 && new && lift > 0) speakers_exploded(); else rover_group(k);
    }
}
module speakers_exploded() {   // speaker out, cup in, along each speaker's own axis
    for (s = [-1, 1]) {
        at_speaker(s) translate([0, 0, 2 + 25]) speaker50();
        at_speaker(s) translate([0, 0, -30]) R() speaker_cup_local();
    }
}

// ---------------------------------------------------------------- bench sub-assemblies
module bench_floor() {   // upside down, as it lies on the bench while the nuts go in
    rotate([180, 0, 0]) {
        color(C_OLD) for (s = [-1, 1]) R() floor_half(s);
        color(C_NEW) { translate([0, 0, -12]) R() splice_strap(); translate([25, 0, 0]) R() front_frame();
                       for (p = concat(deck_feet, ff_spacers)) translate([p[0], p[1], -15]) R() deck_spacer(); }
        // the nuts that go into the under-floor pockets now (all of them)
        color("silver") for (p = floor_screw_points()) translate([p[0], p[1], floor_z0 - 8]) hex(5.5, 2.4);
    }
}
module bench_ssd() {
    color(C_OLD) g_hoops();
    translate([0, 0, 25]) v_ssd();
}
module bench_lid() {
    color(C_OLD) R() top_plate();
    color(C_NEW) { translate([0, 0, 25]) R() lidar_hat(); translate([0, 0, 40]) R() respeaker_mount(); translate([0, 0, 70]) R() respeaker_cover(); }
    translate([0, 0, 60]) translate([lidar_xc, 0, lidar_mount_z]) rplidar_a1();
    translate([0, 0, 50]) rs_frame() respeaker();
}

// ---------------------------------------------------------------- main
if (mode == "render") {
if (step_id(step) == "bench_floor") bench_floor();
else if (step_id(step) == "bench_ssd") bench_ssd();
else if (step_id(step) == "bench_lid") bench_lid();
else if (step_id(step) == "deck_prep") {
    v_chassis();
    cables_matching(["rover switch", "OTG", "left speaker (raceway)"]);
}
else rover_upto(step, true);
}
