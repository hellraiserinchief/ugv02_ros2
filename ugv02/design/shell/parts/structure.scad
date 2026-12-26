// Bolted structure: everything that carries load or sets a sensor pose.
// All modules are modelled in deck coordinates, as assembled.

// ================================================================ layout (deck frame)
batt_c   = [-7.5, 23.5];                // LiFePO4 centre; spans X −85..70, Y −14..61 (left of centre; the right hoop foot clears the hub, the left side clears the speaker pod)
hub_c    = [21.5, -51];                  // USB hub flat on the right floor (A ports face −Y, input faces the battery)
ssd_c    = [batt_c[0] - 11.5, batt_c[1]];   // SSD flat on the hoop bridges, on top of the battery; set back so the front hoop's
                                         // right foot screw clears both the deck's Pi-grid hole and the driver-board access hole
hoop_xs  = [for (i = [0, 2]) ssd_c[0] + ssd_holes[i][0]];   // hoops under the SSD's bottom screw lines
hoop_w   = 16;  hoop_t = 3;
batt_gap = 2;  batt_gap_top = 1.5;   // battery clearance in the hoops: sides (room for foam tape), top (limited: the SSD sits on the bridge under the TX2)
hoop_top = floor_top + batt_dims[2] + batt_gap_top + hoop_t;  // SSD seat (z 63.5; SSD top 70.5, the TX2 PCB underside is at 72)
buck_c   = [86, 0];                     // buck converter in the nose, long axis along Y
spk_xs   = [-10, -45.5];                // speaker X [left, right]; the right one sits behind the hub
spk_z    = 42;                          // speaker centre on the lower chine facet
function spk_x(s) = s > 0 ? spk_xs[0] : spk_xs[1];
fan_c    = [65, -48, 94.5];             // 40 mm intake fan centre; blows toward −X over the carrier
amp_on_hub = [hub_c[0] + 22, hub_c[1], floor_top + hub_body[2]];   // PAM8403 taped to the hub lid
// Lidar hat: a short turret that sits ON the lid (the top plate) at the rear and bolts
// through it. The tail overhangs the rear face like a cap's brim (~32 mm).
lidar_xc = -85;
hat_floor_t = 3;  hat_boss_h = 7;
well_floor = [sh_top_z, sh_top_z + hat_floor_t];   // the hat's floor, resting on the lid
lidar_mount_z = well_floor[1] + hat_boss_h;         // 136
well_rim_z = lidar_mount_z - 1;                     // turret walls stop just under the lidar base
// E-stop on top of the nose, head up: slap it from the front, either side or above. It
// goes through the left nose cap's top flat into a shelf on the front former (left half),
// so a slap loads the frame, not the cap. Body (32 square, 30 deep) hangs ahead of the
// former, above the TX2's front edge and left of the camera.
estop_c  = [85, 36, sh_top_z];          // centre of the cap's outer face (head points +Z); Y clear of the cap's top screw tab (Y 3…17)
estop_shelf_t = 3;
// (body 32 along X, 35 along Y: X is the tight way, between the front former and the nose chamfer)
mast_x   = [-95.6, -89];                 // mast legs X span (just behind the TX2 rear edge)
beam_x   = [-98, -93];                    // top beam X span
beam_top = sh_top_z - (skin + fit) - 8 - 0.5;   // under the rear former band; ties the legs
beam_h   = 6;
mast_y   = 38;
tower_d  = 10;
floor_x  = [-107, 86];
// Behind the battery, right against the deck's display cut-out (X −86.8…−65.5, Y ±26.65):
// the rover's switch, charge port and antenna come up from the chassis through the
// cut-out and this hole to the rear bulkhead. (The battery's rear 20 mm covers the
// front of the cut-out; the buck in the nose leaves no room to move it forward.)
deck_disp_cut = [[-86.8, -65.5], [-26.65, 26.65]];
floor_wire_hole = [[-108, batt_c[0] - batt_dims[0] / 2 - 1.5], [-28, 28]];
drv_access = [[33, 70], [-30, 30]];   // over the deck cut-out in front of the ESP32 driver board
splice_x = [-54, -20, 20];   // the strap stops short of the driver-board access hole and of the deck display cut-out
tie_slots = [[-60, 53, 0], [-30, 53, 0], [20, 53, 0], [40, -62, 0], [78, 40, 90],
             [-90, 61, 0]];   // last: tie for the parked charge leads, left-rear corner
splice_dy = 6;
rail_bolts_x = [-55, 0, 55];
// Free-standing spacers: they're screwed to the floor (and the front frame) from above
// and just stand on the deck plate, on spots with no hole or slot under them (checked
// against the DXF: ≥ 9 mm from any deck feature). Nothing is screwed into the rover:
// take out the rail bolts and the whole body lifts off.
deck_feet = [[-81, 45], [-81, -45], [47, 65], [47, -65]];

io_items = [ // [type, Y, Z] on the rear bulkhead (Y as seen in deck frame)
    ["oled130", 22, 58], ["oled091", -22, 46],   // TX2 1.3" (left), rover 0.91" (right, lower)
    ["switch", 20, 30], ["dc", 4, 30], ["button12", -14, 30],
    // antennas low on the bulkhead so the upright whips stay below the lidar scan plane
    ["rpsma", 58, 26], ["rpsma", -58, 26], ["sma", -60, 42]];
bulk_y = 66;  bulk_z = [floor_top, 76];  bulk_t = 4;   // the I/O plate, ±bulk_y wide
rt_foot_y = 52;   // the rear tower's foot stays narrower: the battery leads park at Y 55…72

// The speaker sits on the lower chine facet, which runs from (base_w, base) to (chine_w, chine)
spk_ang = atan2(sh_chine_w - sh_base_w, sh_chine_z - sh_base_z);   // lean from vertical
function lower_facet_y(z) = sh_base_w + (z - sh_base_z) * tan(spk_ang);
module at_speaker(s) {   // s = +1 left / −1 right; +Z = cone axis, pointing out of the shell
    translate([spk_x(s), s * (lower_facet_y(spk_z) - skin - 1.2 - 2), spk_z])
        rotate([0, 0, s > 0 ? 0 : 180]) rotate([-90 - spk_ang, 0, 0]) children();
}

// ================================================================ helpers

// Hook points: each panel has tongues at its bottom edge that go through windows
// in the floor lip (tilt the panel in, tongues first, then swing it upright).
function hook_pt(x, s) = ray_to_margin([x, 0, floor_top + 2], [0, s, 0], skin + fit + lip_w / 2);
// hooks sit clear of the speaker pods (left X −38…18, right X −73…−17) and the TX2 towers
hooks_left  = [for (x = [-85, -55, 50]) hook_pt(x, 1)];
hooks_right = [for (x = [2, 18, 50]) hook_pt(x, -1)];
// the band between the skin's inner face and just inside the lip
// the room a panel leaves for the floor lip along its bottom edge
module lip_clearance() lip_band(skin, skin + fit + lip_w + fit, floor_top - 1, floor_top + lip_h);
module lip_band(t0, t1, z0, z1) {
    intersection() {
        difference() {
            shell_inset(t0);
            shell_inset(t1);
        }
        translate([-RR, -RR, z0]) cube([2 * RR, 2 * RR, z1 - z0]);
    }
}
module hook_windows(pts) {   // negative: windows through the lip
    for (p = pts) intersection() {
        lip_band(skin + fit - 1, skin + fit + lip_w + 1, floor_top - 1, floor_top + hook_h + 0.6);
        translate([p[0], p[1], 0]) cylinder(d = hook_w + 2 * fit, h = 100);
    }
}
module hook_tongues(pts) {   // positive, on the panel: from its skin through the lip window
    for (p = pts) intersection() {
        lip_band(skin - 1, skin + fit + lip_w + hook_reach, floor_top + 0.3, floor_top + 0.3 + hook_h);
        translate([p[0], p[1], 0]) cylinder(d = hook_w, h = 100);
    }
}

module floor_lip() {
    intersection() {
        difference() {
            shell_inset(skin + fit);
            shell_inset(skin + fit + lip_w);
        }
        translate([-RR, -RR, floor_top - eps]) cube([2 * RR, 2 * RR, lip_h + eps]);
    }
}
// ================================================================ floor halves
// Floor plate at z 10..14 resting on the side rails. It carries the TX2 towers,
// panel lip + magnets, and the screw points for battery hoops, hub, buck,
// speaker pods and the rear tower.
module floor_outline_2d(s) {
    intersection() {
        // footprint of the shell grown by 18 mm, so the floor covers the rail T-nut line
        shell_section(floor_top + 0.5, 18);
        translate([floor_x[0], s > 0 ? 0 : -RR]) square([floor_x[1] - floor_x[0], RR]);
    }
}

function in_battery(p) = abs(p[0] - batt_c[0]) < batt_dims[0] / 2 + 1 && abs(p[1] - batt_c[1]) < batt_dims[1] / 2 + 1;
function in_hub(p) = abs(p[0] - hub_c[0]) < hub_flange[0] / 2 + 1 && abs(p[1] - hub_c[1]) < hub_flange[1] / 2 + 1;
function towers_for(s) = [for (h = tx2_holes) if (sign(h[1]) == s) h];

module floor_half(s) {   // s = +1 left, −1 right
    difference() {
        union() {
            translate([0, 0, floor_z0]) linear_extrude(floor_t) floor_outline_2d(s);
            // panel lip and magnet posts on this half
            intersection() {
                floor_lip();
                translate([floor_x[0], s > 0 ? 0 : -RR, 0]) cube([floor_x[1] - floor_x[0], RR, 100]);
            }
            // TX2 towers (gussets clipped to stay inside the shell, clear of the formers' cap tabs
            // and of the nose cap's seam ribs)
            intersection() {
            difference() {
                shell_inset(skin + 0.5); cap_tabs_keepout("front");
                intersection() { region("front", fit); shell_inset(skin - 1); difference() { shell_inset(skin - 1); shell_inset(skin + rib_depth + fit); } }
            }
            for (h = towers_for(s)) translate([h[0], h[1], floor_top - eps]) {
                cylinder(d = tower_d, h = tx2_pcb_z - floor_top + eps);
                // gussets only along ±Y, and none pointing into the battery or under the hub
                for (a = [90, 270]) if (!in_battery([h[0] + 13 * cos(a), h[1] + 13 * sin(a)]) && !in_hub([h[0] + 13 * cos(a), h[1] + 13 * sin(a)])) rotate(a) hull() {
                    translate([0, -1.5, 0]) cube([tower_d / 2 + 7, 3, 0.01]);
                    translate([0, -1.5, 0]) cube([tower_d / 2, 3, 30]);
                }
            }
            }
        }
        // rail T-nut bolts: M3 × 8 into 20-series drop-in nuts; head counterbore
        for (x = rail_bolts_x) translate([x, s * rail_y, floor_z0]) {
            translate([0, 0, -1]) cylinder(d = m3_clear, h = floor_t + 2);
            translate([0, 0, floor_t - 2.6]) cylinder(d = m3_cbore_d, h = 3);
        }
        // deck spacers: countersunk M3 × 10 down through the floor into the spacer (flush: the battery
        // and the hub sit over some of them)
        for (p = deck_feet) if (sign(p[1]) == s) spacer_screw_hole(p, floor_top);
        // TX2 tower bolt + side-entry nut 10 below the top
        for (h = towers_for(s)) translate([h[0], h[1], tx2_pcb_z - 10]) rotate(s > 0 ? 0 : 180) side_nut_trap(below = 20, above = 11);
        // splice: a strap underneath, bolts up through it, nuts sunk flush in the floor top
        for (x = splice_x) nut_from_above([x, s * splice_dy], floor_z0, floor_t);
        // front rabbet: the front frame's tongue slides in under here
        translate([floor_x[1] - 12, -41, floor_z0 - 1]) cube([13, 82, 1 + 2]);
        // access hole over the deck window where the UGV02 driver board's USB-C ports face
        // (lift the battery to reach the board; cables drop into the raceway here)
        translate([drv_access[0][0], drv_access[1][0], 0]) linear_extrude(30)
            offset(r = 4) offset(delta = -4) square([drv_access[0][1] - drv_access[0][0], drv_access[1][1] - drv_access[1][0]]);
        // pass-holes into the under-floor raceway (see vitamins/cables.scad)
        for (p = floor_passes) translate([p[0] - p[2] / 2, p[1] - p[3] / 2, 0]) cube([p[2], p[3], 30]);
        // zip-tie slot pairs along the main runs
        for (t = tie_slots) translate([t[0], t[1], 0]) rotate(t[2]) for (dy = [-4, 4])
            translate([-1, dy - 1.75, 0]) cube([2, 3.5, 30]);

        // screw points with nuts underneath: hoops, hub, buck, pods, rear tower, front frame
        for (p = floor_screw_points()) if (sign(p[1]) == s || p[1] == 0) nut_from_below([p[0], p[1], floor_z0]);
        hook_windows(s > 0 ? hooks_left : hooks_right);
        for (p = ff_bolts) if (sign(p[1]) == s) { translate([p[0], p[1], floor_z0 - 1]) cylinder(d = m3_clear, h = floor_t + 2); ff_nut_slot(p); }
        // lip notch under the speaker pod plate (lets the speakers sit low enough to clear the TX2)
        translate([spk_x(s) - 30, s > 0 ? 70 : -RR, floor_top - eps]) cube([60, RR - 70, lip_h + 1]);
        if (hex_lighten) translate([0, 0, floor_z0 - 1]) linear_extrude(floor_t + 2) floor_hex_2d(s);
    }
}


// ---------------------------------------------------------------- hex lightening
module hex_grid_2d(x0, x1, y0, y1, af = hex_af, web = hex_web) {
    p = af + web; r = af / 2 / cos(30);
    for (i = [floor(x0 / (p * cos(30))) : ceil(x1 / (p * cos(30)))],
         j = [floor(y0 / p) - 1 : ceil(y1 / p) + 1])
        translate([i * p * cos(30), j * p + (i % 2 == 0 ? 0 : p / 2)]) rotate(30) circle(r = r, $fn = 6);
}
module floor_hex_2d(s) {
    difference() {
        intersection() {
            hex_grid_2d(floor_x[0], floor_x[1], s > 0 ? 0 : -120, s > 0 ? 120 : 0);
            offset(delta = -hex_border) floor_outline_2d(s);
            shell_section(floor_top + 0.5, -(skin + fit + lip_w + hex_border));   // stay inside the lip
        }
        // solid rings and bands
        for (p = concat(floor_screw_points(), deck_feet, [for (x = rail_bolts_x) [x, s * rail_y]],
                        [for (x = splice_x) [x, s * splice_dy]],
                        [for (t = tie_slots) [t[0], t[1]]]))
            translate(p) circle(r = 7.5);
        for (h = towers_for(s)) translate(h) circle(r = 16);
        translate([-RR, -splice_dy - 9]) square([2 * RR, 2 * (splice_dy + 9)]);           // centre splice
        translate([floor_x[1] - 14, -45]) square([30, 90]);                               // front rabbet
        translate([-RR, -RR]) square([RR - 82, 2 * RR]);                                   // rear tower foot
        translate([drv_access[0][0] - 4, drv_access[1][0] - 4]) square([drv_access[0][1] - drv_access[0][0] + 8, drv_access[1][1] - drv_access[1][0] + 8]);
        for (p = floor_passes) translate([p[0] - p[2] / 2 - 4, p[1] - p[3] / 2 - 4]) square([p[2] + 8, p[3] + 8]);
    }
}

function floor_screw_points() = concat(
    [for (x = hoop_xs, y = [batt_c[1] - batt_dims[1] / 2 - batt_gap - hoop_t - 3.75, batt_c[1] + batt_dims[1] / 2 + batt_gap + hoop_t + 3.75]) [x, y]],
    [for (h = hub_slots) [hub_c[0] + h[0], hub_c[1] + h[1]]],
    [for (s = [-1, 1], dx = [-14, 14]) [spk_x(s) + dx, s * 70]],
    [for (s = [-1, 1], x = rt_screw_x) [x, s * 46]],
    [for (f = former_feet_all()) if (f[0] > floor_x[0] && f[0] < floor_x[1]) [f[0], f[1]]]   // frame formers
);

// ================================================================ small parts
module deck_spacer() {   // floor / front frame → deck plate, 10 tall, closed bottom (stands on the plate)
    difference() { cylinder(d = 10, h = floor_z0); translate([0, 0, 2]) cylinder(d = m3_tap, h = floor_z0); }
}
module spacer_screw_hole(p, ztop) translate([p[0], p[1], floor_z0 - 1]) {   // through the plate above a spacer, countersunk
    cylinder(d = m3_clear, h = ztop - floor_z0 + 2);
    translate([0, 0, ztop - floor_z0 + 1 - 1.7]) cylinder(d1 = m3_clear, d2 = 6.4, h = 1.7 + eps);
}
module splice_strap() {   // under the floor seam, z 7..10
    difference() {
        translate([splice_x[0] - 10, -splice_dy - 7, floor_z0 - 3]) cube([splice_x[2] - splice_x[0] + 20, 2 * splice_dy + 14, 3]);
        for (x = splice_x, s = [-1, 1]) translate([x, s * splice_dy, 0]) {
            cylinder(d = m3_clear, h = 20);
            translate([0, 0, floor_z0 - 3 - 1]) cylinder(d = m3_cbore_d, h = 1 + 1.5);
        }
    }
}

// ================================================================ front frame
// A chevron plate under the nose. It carries the front panel lip/magnets, rests
// on the deck through feet, and laps under the floor halves.
// front frame → floor halves: M3 down through the floor's rabbet lap and the tongue. The nut
// sits mostly in a pocket in the tongue's top (dropped in before the floor goes on); the
// rest rides in a slot under the lap that is open to the front, so the floor slides over it.
ff_bolts = [for (s = [-1, 1]) [80, s * 30]];
ff_nut_in_tongue = 1.6;
ff_spacers = [for (s = [-1, 1]) [96, s * 10]];   // one free-standing spacer under each front-frame half, on a clear deck spot
module ff_nut_slot(p) translate([p[0], p[1], floor_z0 + 2 - eps])   // in the floor, under the lap
    hull() { hex(m3_nut_af, m3_nut_h - ff_nut_in_tongue + 0.2); translate([floor_x[1] + 5 - p[0], 0, 0]) hex(m3_nut_af, m3_nut_h - ff_nut_in_tongue + 0.2); }
// printed as two halves split at Y = 0 (the box nose is too wide for the bed in one piece);
// each half has its own floor bolt and half of the tongue
module front_frame_half(s) intersection() { front_frame(); translate([-RR, s > 0 ? 0 : -RR, -RR]) cube([2 * RR, RR, 2 * RR]); }
module front_frame() {
    difference() {
        union() {
            intersection() {
                union() {
                    translate([0, 0, floor_z0]) linear_extrude(floor_t)
                        intersection() {
                            shell_section(floor_top + 0.5, -(skin + fit));
                            translate([floor_x[1], -RR]) square([RR, 2 * RR]);
                        }
                    floor_lip();
                }
                translate([floor_x[1], -RR, 0]) cube([RR, 2 * RR, 100]);
            }
            // tongue into the floor halves' front rabbet (z 10..12)
            translate([floor_x[1] - 12 + fit, -40, floor_z0]) cube([12 + 2, 80, 2]);
        }
        // bolts down through the floor lap into nuts dropped into the tongue's top
        for (p = ff_bolts) translate([p[0], p[1], 0]) {
            translate([0, 0, -1]) cylinder(d = m3_clear, h = 30);
            translate([0, 0, floor_z0 + 2 - ff_nut_in_tongue]) hex(m3_nut_af, ff_nut_in_tongue + eps);
        }
        for (s = [-1, 1]) nut_from_below([105, s * (kinect_up_y[0] + kinect_up_y[1]) / 2, floor_z0]);   // Kinect bracket feet
        for (p = ff_spacers) spacer_screw_hole(p, floor_top);   // deck spacers
        for (y = [-22, 22]) translate([buck_c[0], buck_c[1] + y, floor_z0 - 1]) cylinder(d = m3_tap, h = 10);   // buck board (self-tap)
    }
}

// ================================================================ rear tower
// The rear tower: foot, lidar mast legs and top beam, plus four pads
// that the separate I/O plate (flush with the shell's rear wall) screws to. A new
// port only means reprinting the flat I/O plate.
rt_x0 = sh_tail_x;                 // I/O plate outer face
rt_screw_x = [-103, -91];          // rear tower foot → floor screws (Y ±46)
io_pad_t = 7;                      // tower pads behind the plate
// I/O plate screws [Y, Z]: clear of every port and of its nut / module behind the plate
io_plate_screws = [for (s = [-1, 1]) each [[s * 31, 19.5], [s * 59, 68]]];
io_web_y = [52, 55];   // where the diagonal webs meet the plate (outboard of both OLED boards)
io_web_z0 = 50;        // ...from this height up: the rover's SMA antenna sits under the right one
module io_cut(t, h = 20) {         // panel cut-outs, drilled along +X from the outer face
    if (t == "switch")  rotate([0, 90, 0]) cylinder(d = deck_io[0][1], h = h, center = true);
    if (t == "dc")      rotate([0, 90, 0]) cylinder(d = deck_io[1][1], h = h, center = true);
    if (t == "sma")     rotate([0, 90, 0]) cylinder(d = 6.6, h = h, center = true);
    if (t == "rpsma")   rotate([0, 90, 0]) cylinder(d = rpsma_hole, h = h, center = true);
    if (t == "button12") rotate([0, 90, 0]) cylinder(d = btn12_hole, h = h, center = true);
    if (t == "oled130") {
        cube([h, oled_window[0], oled_window[1]], center = true);
        for (y = [-1, 1], z = [-1, 1]) translate([0, y * oled_holes[0] / 2, z * oled_holes[1] / 2])
            rotate([0, 90, 0]) cylinder(d = 2.5, h = h, center = true);
    }
    if (t == "oled091") {
        cube([h, oled091_window[0], oled091_window[1]], center = true);
        for (y = [-1, 1]) translate([0, y * deck_oled_holes_dy / 2, 0]) rotate([0, 90, 0]) cylinder(d = 3.2, h = h, center = true);
    }
}

// The I/O plate: flat, prints face-down; 4 countersunk M3 × 10 into nuts in the tower pads
module io_plate() {
    difference() {
        translate([rt_x0, -bulk_y, bulk_z[0]]) cube([bulk_t, 2 * bulk_y, bulk_z[1] - bulk_z[0]]);
        for (it = io_items) translate([rt_x0 + bulk_t / 2, it[1], it[2]]) io_cut(it[0], bulk_t + 2);
        for (p = io_plate_screws) translate([rt_x0 - 1, p[0], p[1]]) rotate([0, 90, 0]) {
            cylinder(d = m3_clear, h = bulk_t + 2);
            translate([0, 0, 1 - eps]) cylinder(d1 = 6.4, d2 = m3_clear, h = 1.7);
        }
    }
}
module io_pads() {   // behind the plate: low pads on the foot, high pads on the diagonal webs' ends
    x0 = rt_x0 + bulk_t + fit;
    for (s = [-1, 1]) {
        translate([x0, s > 0 ? 28.5 : -40, floor_top]) cube([io_pad_t, 11.5, 25 - floor_top]);
        mirror([0, s > 0 ? 0 : 1, 0]) hull() {   // grows out of the web end at 45°
            translate([x0, io_web_y[0], io_web_z0]) cube([io_pad_t, io_web_y[1] - io_web_y[0], bulk_z[1] - io_web_z0]);
            translate([x0, io_web_y[0], 61]) cube([io_pad_t, bulk_y - 2 - io_web_y[0], bulk_z[1] - 61]);
        }
    }
}
// diagonal webs (plan view): from each mast leg's outer face out to the plate's edge, so the
// OLED boards behind the plate have the middle to themselves. They start 50 up at the plate
// and slope down to the foot at the leg (steeper than 45°: no support).
module io_webs() for (s = [-1, 1]) mirror([0, s > 0 ? 0 : 1, 0]) hull() {
    translate([mast_x[0], mast_y + 1.5, floor_top]) cube([0.01, 3, bulk_z[1] - floor_top]);
    translate([rt_x0 + bulk_t + fit, io_web_y[0], io_web_z0]) cube([0.01, io_web_y[1] - io_web_y[0], bulk_z[1] - io_web_z0]);
}
module io_pad_nuts() {   // M3 along X; nut pockets open upward (high pads) or inboard (low pads)
    for (p = io_plate_screws) translate([rt_x0 + bulk_t + fit + 2.5, p[0], p[1]]) {
        rotate([0, 90, 0]) translate([0, 0, -4]) cylinder(d = m3_clear, h = io_pad_t + 2);
        rotate([30, 0, 0]) rotate([0, 90, 0]) hex(m3_nut_af, m3_nut_h);
        if (p[1] > 40) translate([0, -m3_nut_af / 2, 0]) cube([m3_nut_h, m3_nut_af, 20]);
        else translate([0, p[0] > 0 ? -10 : 0, -m3_nut_af / 2]) cube([m3_nut_h, 10, m3_nut_af]);
    }
}

module rear_tower() {
    beam_z = [beam_top - beam_h, beam_top];
    x0 = rt_x0 + bulk_t + fit;   // behind the I/O plate
    difference() {
        union() {
            io_pads();
            // foot on the floor
            intersection() {   // stays inside the floor lip at the tail chamfers
                translate([x0, -rt_foot_y, floor_top]) cube([mast_x[1] + 3 - x0, 2 * rt_foot_y, 4]);
                shell_inset(skin + fit + lip_w + 0.3);
            }
            io_webs();
            // mast legs
            for (s = [-1, 1]) translate([mast_x[0], s * mast_y - 4.5, floor_top])
                cube([mast_x[1] - mast_x[0], 9, beam_z[1] - floor_top]);
            // top beam
            translate([beam_x[0], -mast_y - 4.5, beam_z[0]]) cube([beam_x[1] - beam_x[0], 2 * mast_y + 9, beam_z[1] - beam_z[0]]);
        }
        io_pad_nuts();
        // foot screws to the floor
        for (s = [-1, 1], x = rt_screw_x) translate([x, s * 46, floor_top - 1]) {
            cylinder(d = m3_clear, h = 10);
            translate([0, 0, 5]) cylinder(d = m3_cbore_d, h = 30);
        }
        // deck I/O wiring comes up through the floor and this notch in the foot
        translate([floor_wire_hole[0][0] - 2, floor_wire_hole[1][0], floor_top - 1]) cube([floor_wire_hole[0][1] - floor_wire_hole[0][0] + 4, floor_wire_hole[1][1] - floor_wire_hole[1][0], 10]);
        // zip-tie slots through the mast legs (lidar USB, OLED, antennas run up/down here)
        for (s = [-1, 1], z = [50, 90]) translate([mast_x[0] - 1, s * mast_y - 1.75, z]) cube([mast_x[1] - mast_x[0] + 2, 3.5, 2]);
    }
}

// ================================================================ battery hoops (+ SSD seat)
module battery_hoop() {   // at origin X; spans the battery in Y
    y0 = batt_c[1] - batt_dims[1] / 2 - batt_gap - hoop_t;
    y1 = batt_c[1] + batt_dims[1] / 2 + batt_gap;
    difference() {
        union() {
            translate([-hoop_w / 2, y0, floor_top]) cube([hoop_w, hoop_t, hoop_top - floor_top]);
            translate([-hoop_w / 2, y1, floor_top]) cube([hoop_w, hoop_t, hoop_top - floor_top]);
            translate([-hoop_w / 2, y0, hoop_top - hoop_t]) cube([hoop_w, y1 + hoop_t - y0, hoop_t]);
            for (y = [y0 - 7, y1 + hoop_t]) translate([-hoop_w / 2, y, floor_top]) cube([hoop_w, 7, 3]);
        }
        for (y = [y0 - 3.75, y1 + hoop_t + 3.75]) translate([0, y, floor_top - 1]) cylinder(d = m3_clear, h = 10);
        // the left speaker's back cup grazes the front hoop's left wall: notch it (both hoops, so they stay identical)
        translate([-hoop_xs[1], 0, 0]) at_speaker(1) translate([0, 0, -3 - spk_depth - spk_cup_wall - 1])
            cylinder(d = 48 + 2 * spk_cup_wall + 1, h = spk_depth + spk_cup_wall);
        // SSD bottom screws (M3 × 4) come up through the bridge from below
        for (h = [ssd_holes[0], ssd_holes[1]]) translate([0, h[1] + ssd_c[1], hoop_top - hoop_t - 1]) {
            cylinder(d = m3_clear, h = hoop_t + 2);
            translate([0, 0, -10]) cylinder(d = m3_cbore_d, h = 10 + 1 - 0.01);
        }
    }
}

// ================================================================ speaker pod
// A frame plate parallel to the lower chine facet, just inside the skin, with a
// foot screwed to the floor.
// The pod's frame plate, in the speaker's own frame (also drawn by the "speaker" template)
module speaker_plate_local() {
    difference() {
        translate([-28, -28, -3]) cube([56, 56, 3]);
        translate([0, 0, -5]) cylinder(d = 48, h = 10);
        // speaker screws pass through the plate into the back cup's flange
        for (x = [-1, 1], y = [-1, 1]) translate([x * spk_hole_sq / 2, y * spk_hole_sq / 2, -10])
            cylinder(d = m3_clear, h = 20);
    }
}
// foot: from the bottom edge of the frame plate (local +Y points down) to the floor.
// g grows it on every side (used as the back cup's clearance cut).
module speaker_foot(s, g = 0) {
    hull() {
        at_speaker(s) translate([-28 - g, 25 - g, -3 - g]) cube([56 + 2 * g, 3 + 2 * g, 3 + 2 * g]);
        translate([spk_x(s) - 20 - g, (s > 0 ? 62 : -78) - g, floor_top - g]) cube([40 + 2 * g, 16 + 2 * g, 3 + 2 * g]);
    }
}
module speaker_pod(s) {
    difference() {
        union() {
            at_speaker(s) speaker_plate_local();
            speaker_foot(s);
        }
        for (dx = [-14, 14]) translate([spk_x(s) + dx, s * 70, floor_top - 1]) {
            cylinder(d = m3_clear, h = 20);
            translate([0, 0, 4]) cylinder(d = m3_cbore_d, h = 40);
        }
    }
}

// ================================================================ speaker back cup
// A sealed back box behind each driver. It protects the cone and magnet (and
// keeps loose screws and nuts off the magnet) and improves the bass. It bolts on
// with the speaker's own 4 screws: frame → pod plate → cup flange (self-tap).
spk_cup_wall = 2;
module speaker_cup(s) { at_speaker(s) speaker_cup_local(); }
module speaker_cup_local() {   // in the speaker frame: flange against the back of the pod plate
    d_in = 48; depth = spk_depth - 1;   // ~4 mm of air behind the driver's magnet
    difference() {
        union() {
            translate([-28, -28, -3 - 3]) cube([56, 56, 3]);                                     // flange
            translate([0, 0, -3 - depth - spk_cup_wall]) cylinder(d = d_in + 2 * spk_cup_wall, h = depth + spk_cup_wall);
        }
        translate([0, 0, -3 - depth]) cylinder(d = d_in, h = depth + 1);                         // cavity
        for (x = [-1, 1], y = [-1, 1]) translate([x * spk_hole_sq / 2, y * spk_hole_sq / 2, -20]) cylinder(d = m3_tap, h = 30);
        // speaker lead: one hole each side (front-facing on the left pod is local +X, on the right
        // pod local -X; downward is blocked by the pod foot, upward by the TX2 carrier). Hot-glue the spare.
        for (sx = [-1, 1]) translate([sx * 22, 0, -3 - depth / 2]) rotate([0, sx * 90, 0]) cylinder(d = 6, h = 10);
        // clear the pod's foot wedge (the flange's lower edge reaches down to the floor);
        // same in both pods, so the left pod's foot is mapped back into the speaker frame
        // (swept sideways so no slivers are left at the flange corners)
        hull() for (dx = [-12, 12]) translate([dx, 0, 0])
            rotate([90 + spk_ang, 0, 0]) translate([-spk_x(1), -(lower_facet_y(spk_z) - skin - 1.2 - 2), -spk_z])
                speaker_foot(1, 0.4);
    }
}

// ================================================================ fan bracket
// Bolts through the TX2 front-right mounting hole (A1) on top of the carrier and
// holds the 40 mm intake fan in front of the carrier edge, blowing back over the board.
fan_anchor = [for (h = tx2_holes) if (h[0] > 0 && h[1] < 0) h][0];   // front-right mounting hole (A1); the fan sits right of the camera
module fan_bracket() {
    plate_x = fan_c[0] + 5;
    difference() {
        union() {
            intersection() {   // plate with rounded-off top corners (clears the nose skin)
                translate([plate_x, fan_c[1] - 21, tx2_top_z]) cube([3, 42, fan_c[2] + 22 - tx2_top_z]);
                union() {
                    translate([plate_x - 1, fan_c[1], fan_c[2]]) rotate([0, 90, 0]) cylinder(r = 26, h = 5);
                    translate([plate_x - 1, fan_c[1] - 21, tx2_top_z - 1]) cube([5, 42, fan_c[2] - tx2_top_z + 1]);
                }
            }
            hull() {
                translate([plate_x, fan_c[1] - 21, tx2_top_z]) cube([3, 6, 6]);
                translate([fan_anchor[0], fan_anchor[1], tx2_top_z]) cylinder(d = 9, h = 4);
            }
        }
        translate([plate_x - 1, fan_c[1], fan_c[2]]) rotate([0, 90, 0]) cylinder(d = 38, h = 6);
        for (h = fan40_holes) translate([plate_x - 1, fan_c[1] + h[0], fan_c[2] + h[1]]) rotate([0, 90, 0]) cylinder(d = m3_tap, h = 6);
        translate([fan_anchor[0], fan_anchor[1], tx2_top_z - 1]) cylinder(d = m3_clear, h = 10);
    }
}

// ================================================================ lidar hat
// A low turret on the lid at the rear: a 3 mm floor that sits on the top plate, walls
// with a 45° chamfered rim, and 4 bosses the lidar sits on (M2.5 from below, nuts on
// top). 4 M3 bolt it through the top plate (nuts under the plate), so lid, hat, lidar
// and ReSpeaker lift off together. The lidar's plug sits inside the turret; its wires
// go down through a slot in the floor and the plate.
lidar_holes_deck = [for (h = lidar_holes) [lidar_xc + h[0], h[1]]];
well_x = [lidar_xc - (lidar_L - lidar_axis_from_head) - 3, lidar_xc + lidar_axis_from_head + 3];
well_y = 43;
well_wall = 2.4;
// hat → top plate bolts: on the plate (x ≥ seam_rear_x + 12, clear of the rear former seat),
// clear of the lidar screws, the plug slot and the heatsink's nuts room
hat_bolts = [[well_x[1] - 7, -38], [well_x[1] - 7, 38], [seam_rear_x + 16, -38], [seam_rear_x + 16, 38]];
// plug-wire slot through the plate: the part of the connector slot over the plate, ahead of the rear former
hat_wire_slot = [[max(lidar_xc + lidar_conn_slot[0][0], seam_rear_x + 13), lidar_xc + lidar_conn_slot[0][1]], lidar_conn_slot[1]];
module lidar_hat() {
    difference() {
        union() {
            translate([well_x[0], -well_y, well_floor[0]]) cube([well_x[1] - well_x[0], 2 * well_y, well_floor[1] - well_floor[0]]);
            difference() {
                hull() {
                    translate([well_x[0], -well_y, well_floor[0]]) cube([well_x[1] - well_x[0], 2 * well_y, well_rim_z - well_floor[0] - 4]);
                    translate([well_x[0] + 4, -well_y + 4, well_floor[0]]) cube([well_x[1] - well_x[0] - 8, 2 * well_y - 8, well_rim_z - well_floor[0]]);
                }
                translate([well_x[0] + well_wall, -well_y + well_wall, well_floor[1]]) cube([well_x[1] - well_x[0] - 2 * well_wall, 2 * (well_y - well_wall), 50]);
            }
            for (h = lidar_holes_deck) translate([h[0], h[1], well_floor[1] - eps]) cylinder(d = 7, h = lidar_mount_z - well_floor[1] + eps);
        }
        // lidar M2.5 screws from below (fit before the hat goes on the lid), nuts on top in the bosses
        for (h = lidar_holes_deck) translate([h[0], h[1], well_floor[0] - 1]) {
            cylinder(d = m25_clear, h = 20);
            translate([0, 0, lidar_mount_z - well_floor[0] + 1 - m25_nut_h]) hex(m25_nut_af, m25_nut_h + 1);
            translate([0, 0, 1 - 1.6]) cylinder(d = 5, h = 1.6 + 0.6);   // head recess (flush with the floor's underside)
        }
        // M3 bolts through the lid, heads counterbored in the floor
        for (b = hat_bolts) translate([b[0], b[1], well_floor[0] - 1]) { cylinder(d = m3_clear, h = 10); translate([0, 0, 1 + 1]) cylinder(d = m3_cbore_d, h = 10); }
        // the plug and its wires drop through here
        translate([lidar_xc + lidar_conn_slot[0][0], lidar_conn_slot[1][0], well_floor[0] - 1])
            cube([lidar_conn_slot[0][1] - lidar_conn_slot[0][0], lidar_conn_slot[1][1] - lidar_conn_slot[1][0], 10]);
        // drain slots
        for (x = [lidar_xc - 20 : 10 : lidar_xc + 20]) translate([x - 1.5, -12, well_floor[0] - 1]) cube([3, lidar_conn_slot[1][0] - 2 + 12, 10]);
    }
}
module hat_plate_cuts() {   // in the top plate
    for (b = hat_bolts) translate([b[0], b[1], sh_top_z - 10]) cylinder(d = m3_clear, h = 20);
    translate([hat_wire_slot[0][0], hat_wire_slot[1][0], sh_top_z - 10]) cube([hat_wire_slot[0][1] - hat_wire_slot[0][0], hat_wire_slot[1][1] - hat_wire_slot[1][0], 20]);
}

// ================================================================ Kinect lite bracket (nose chin)
// Two uprights off the front frame carry a shelf. The Kinect bar sits on it across
// the nose, below the TX2 camera window, and is wider than the body.
kinect_c = [120, 0, 42];                 // front-centre X of the bar footprint centre, Y, underside z
kinect_up_y = [12, 20];                  // uprights between the buck converter and the front lip posts
module kinect_bracket() {
    shelf = [[kinect_c[0] - kinect_dims[0] / 2, kinect_c[0] + kinect_dims[0] / 2 - 6], 44];
    difference() {
        union() {
            // shelf
            translate([shelf[0][0], -shelf[1], kinect_c[2] - 3]) cube([shelf[0][1] - shelf[0][0], 2 * shelf[1], 3]);
            for (s = [-1, 1]) {
                // upright from the front-frame top to the shelf
                translate([100, s > 0 ? kinect_up_y[0] : -kinect_up_y[1], floor_top])
                    cube([6, kinect_up_y[1] - kinect_up_y[0], kinect_c[2] - floor_top]);
                // foot on the front frame
                translate([100, s > 0 ? kinect_up_y[0] : -kinect_up_y[1], floor_top]) cube([9, kinect_up_y[1] - kinect_up_y[0], 3]);
                // gusset to the shelf
                hull() {
                    translate([100, s > 0 ? kinect_up_y[0] : -kinect_up_y[1], kinect_c[2] - 4]) cube([6, kinect_up_y[1] - kinect_up_y[0], 1]);
                    translate([100, s > 0 ? kinect_up_y[0] : -kinect_up_y[1], kinect_c[2] - 18]) cube([1, kinect_up_y[1] - kinect_up_y[0], 1]);
                    translate([112, s > 0 ? kinect_up_y[0] : -kinect_up_y[1], kinect_c[2] - 4]) cube([1, kinect_up_y[1] - kinect_up_y[0], 1]);
                }
            }
        }
        // foot screws (M3, nuts under the front frame)
        for (s = [-1, 1]) translate([105, s * (kinect_up_y[0] + kinect_up_y[1]) / 2, floor_top - 1]) {
            cylinder(d = m3_clear, h = 10); translate([0, 0, 3.5]) cylinder(d = m3_cbore_d, h = 10);
        }
        // Kinect strap slots (velcro) through the shelf
        for (s = [-1, 1], y = [10, 34]) translate([kinect_c[0] - 10, s * y - 1.5, kinect_c[2] - 5]) cube([20, 3, 10]);
    }
}
