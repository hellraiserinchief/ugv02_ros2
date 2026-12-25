// The nose and tail caps (two halves each, screwed to the formers of
// parts/frame.scad) and their cut-outs, plus the ReSpeaker mount. Each cap is
// shell skin ∩ region, plus seam ribs. Modelled in deck coordinates as assembled.

// ReSpeaker flat on the lid, in front of the lidar hat, on a thin printed pedestal.
// Cover, board, pedestal and top plate are clamped by the same 3 M2 screws (nuts
// under the plate), so it lifts off with the lid. Its USB / 3.5 mm edge faces right
// (−Y, toward the hub); 90° plugs drop through a slot in the plate, ahead of
// the TX2 heatsink.
rs_yaw = 90;  rs_ped_h = 3;  rs_x = 12;
rs_C = [rs_x, 0, sh_top_z + rs_ped_h + rs_pcb_t];          // PCB top centre (cover top ≈ z 141.5, lidar scan plane ≈ 173)
module rs_frame() translate(rs_C) rotate(rs_yaw) children();
cam_hfov = 56;  cam_vfov = 36;        // camera window cone (deg); widen if the image vignettes

// ---------------------------------------------------------------- cut-outs
// FOV pyramid from the lens forward, clipped below by a plane that rises 50° outward through the skin, so its edge isn't a flat ceiling
// when the nose cap prints upside down, and it stays clear of the Kinect chin slot below.
cam_clip_x = ray_to_margin(tx2_lens, [1, 0, 0], 0)[0];   // where the lens axis meets the outer skin
// Low enough that the whole cone (down to −vfov/2) passes the skin's inner face; the
// cone itself then sets the window's bottom edge (z ≈ 73.6, clear of the light bar).
cam_clip_z = tx2_top_z - 3;
module camera_window() {
    L = 160; h = L * tan(cam_hfov / 2); v = L * tan(cam_vfov / 2);
    intersection() {
    translate([cam_clip_x, 0, cam_clip_z]) rotate([0, 50, 0]) translate([-RR, -RR, 0]) cube(2 * RR);
    translate(tx2_lens) polyhedron(
        points = [[0, 0, 0], [L, -h, -v], [L, h, -v], [L, h, v], [L, -h, v]],
        faces = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [1, 2, 3, 4]]);
    }
}
// Everything behind the camera opening, out to rib depth: the window cone narrows
// toward the lens, so on its own it leaves seam ribs hanging inside the hole (and in
// the lower part of the view). The tunnel runs straight in (the cap prints face-down,
// so its walls are vertical in print).
module camera_tunnel() {
    hull() for (d = [0, skin + rib_depth + 3]) translate([-d, 0, 0]) intersection() { camera_window(); shell_skin(); }
}
// ---------------------------------------------------------------- face
// The nose face: a dark visor recessed 4 mm into the flat front, with 45° walls (they
// print unsupported with the cap top-down). Inside it: the camera aperture, the fan's
// grille on the right and a matching grille on the left ("cheeks"). Below it, the
// status light bar is the mouth.
visor_y = 66;  visor_z = [80, 104];  visor_d = 4;
module visor_prism(g = 0) {   // the recess (g = 0), or the recess grown by g (its back plate and walls)
    k = g * (sqrt(2) - 1);  K = g * sqrt(2);
    hull() {
        translate([sh_nose_x - visor_d - g, -(visor_y - visor_d) - k, visor_z[0] + visor_d - k])
            cube([eps, 2 * (visor_y - visor_d + k), visor_z[1] - visor_z[0] - 2 * visor_d + 2 * k]);
        translate([sh_nose_x + 1, -(visor_y + 1) - K, visor_z[0] - 1 - K])
            cube([eps, 2 * (visor_y + 1 + K), visor_z[1] - visor_z[0] + 2 + 2 * K]);
    }
}
module visor_shell() intersection() { visor_prism(skin); shell_outer(); }
module fan_grille() {   // vertical slots in the visor's back plate: over the fan on the right, mirrored on the left
    for (sy = [-1, 1], dy = [-15 : 6 : 15]) translate([sh_nose_x - visor_d - skin - 1, sy * -fan_c[1] + dy - 1.6, visor_z[0] + visor_d + 3])
        cube([visor_d + skin + 2, 3.2, visor_z[1] - visor_z[0] - 2 * visor_d - 6]);
}
// status light bar (mouth): a slot through the face; the printed light_bar diffuser
// (clear/natural PETG) fills it flush and carries a 10 mm LED strip (WS2812B) behind
light_y = 45;  light_z = [60, 66];
module light_slot() translate([sh_nose_x - 10, -light_y, light_z[0]]) cube([20, 2 * light_y, light_z[1] - light_z[0]]);
module light_bar() {   // as assembled: tongue in the slot, flange behind the skin; the LED strip's own adhesive sticks it to the flange
    xi = sh_nose_x - skin;   // inner face of the skin
    difference() {
        union() {
            translate([xi, -light_y + fit, light_z[0] + fit]) cube([skin, 2 * (light_y - fit), light_z[1] - light_z[0] - 2 * fit]);   // tongue, flush
            translate([xi - 1.6, -light_y - 4, light_z[0] - 6]) cube([1.6, 2 * light_y + 8, light_z[1] - light_z[0] + 12]);              // flange
        }
    }
}
module light_bar_print() translate([0, 0, -(sh_nose_x - skin - 1.6)]) rotate([0, -90, 0]) light_bar();   // flange on the bed, tongue up
// ---------------------------------------------------------------- ReSpeaker mount
// A flat octagonal ring (the cover's outline) with the 3 M2 bosses bridged to it:
// the board rests on it 3 mm clear of the plate (its header pins drop through slots
// in the plate). Prints flat, nothing overhangs.
rs_ring_in = 33;   // inner octagon circumradius (the board, r 35, overlaps the ring by ≥ 4.5)
module respeaker_mount() rs_frame() respeaker_mount_local();
module respeaker_mount_local() {
    translate([0, 0, -rs_pcb_t - rs_ped_h]) difference() {
        union() {
            difference() {
                rotate(22.5) cylinder(r = rs_cover_r[0], h = rs_ped_h, $fn = 8);
                translate([0, 0, -1]) rotate(22.5) cylinder(r = rs_ring_in, h = rs_ped_h + 2, $fn = 8);
            }
            for (h = rs_holes) hull() {
                translate([h[0], h[1], 0]) cylinder(d = 6, h = rs_ped_h);
                translate([h[0] / norm(h) * (rs_ring_in - 1), h[1] / norm(h) * (rs_ring_in - 1), 0]) cylinder(d = 4, h = rs_ped_h);
            }
        }
        translate([0, 0, rs_ped_h + rs_pcb_t]) rs_plug_slot();
        for (h = rs_holes) translate([h[0], h[1], -1]) cylinder(d = 2.4, h = rs_ped_h + 2);
    }
}
module rs_plug_slot() translate([-rs_d / 2 - 15, -16, -60]) cube([21, 32, 62]);   // stops short of the lid's edge   // local frame, z 0 = board top
module respeaker_mount_print() translate([0, 0, rs_ped_h + rs_pcb_t]) respeaker_mount_local();
module respeaker_plate_cuts() {    // in the top plate: plug slot, header-pin slots, M2 holes
    rs_frame() {
        rs_plug_slot();
        for (s = [-1, 1]) translate([-5, s * 21.6 - 2.25, -30]) cube([22, 4.5, 30]);
        for (h = rs_holes) translate([h[0], h[1], -30]) cylinder(d = 2.4, h = 30);
    }
}

// ReSpeaker cover: a low faceted cap over the bare board. Three posts land on the
// board's own mounting holes and share its M2 screws (M2 × 16: cover post → PCB →
// canopy boss), so the board is clamped. The top is an open hex grille, with
// openings over the 4 mics and the -X (USB / 3.5 mm) edge left open for the plugs.
rs_cover_r = [38, 27];  rs_cover_h = 11;  rs_cover_t = 2;
module respeaker_cover() { rs_frame() respeaker_cover_local(); }
module respeaker_cover_local() {
    difference() {
        union() {
            difference() {
                hull() {   // the skirt rests on the board's top edge (a 1.5 mm vent gap round the board below it)
                    rotate(22.5) cylinder(r = rs_cover_r[0], h = 0.01, $fn = 8);
                    translate([0, 0, rs_cover_h]) rotate(22.5) cylinder(r = rs_cover_r[1], h = 0.01, $fn = 8);
                }
                hull() {
                    translate([0, 0, -1]) rotate(22.5) cylinder(r = rs_cover_r[0] - rs_cover_t, h = 1, $fn = 8);
                    translate([0, 0, rs_cover_h - rs_cover_t]) rotate(22.5) cylinder(r = rs_cover_r[1] - rs_cover_t, h = 0.01, $fn = 8);
                }
            }
            for (h = rs_holes) translate([h[0], h[1], 0]) cylinder(d = 6, h = rs_cover_h);   // clamp posts
        }
        // top grille
        intersection() {
            translate([0, 0, rs_cover_h - rs_cover_t - 1]) linear_extrude(rs_cover_t + 2) hex_grid_2d(-40, 40, -40, 40, 6, 2);
            translate([0, 0, rs_cover_h - rs_cover_t - 1]) rotate(22.5) cylinder(r = rs_cover_r[1] - 4, h = 10, $fn = 8);
        }
        // mic openings through the sloped sides
        for (a = [45 : 90 : 315]) rotate(a) translate([rs_mic_r, 0, -1]) cylinder(d = 9, h = 30);
        // USB / jack edge open
        translate([-60, -16, -1]) cube([60 - 22, 32, rs_cover_h + 2]);
        // M2 screws through the posts, heads recessed
        for (h = rs_holes) translate([h[0], h[1], -1]) {
            cylinder(d = 2.4, h = 30);
            translate([0, 0, rs_cover_h - 1.6 + 1]) cylinder(d = 4.4, h = 5);
        }
    }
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
    for (z = [86 : 7 : 114], y = [[14, 40], [-54, -44]]) translate([sh_tail_x - 5, y[0], z]) cube([30, y[1] - y[0], 3]);
}
// E-stop bushing through the nose cap's top: Ø23.5, teardrop toward −X (up while the cap
// prints face-down), tip clipped under the switch's Ø32 collar
module estop_cap_hole() translate([estop_c[0], estop_c[1], estop_c[2] - skin - 1]) intersection() {
    linear_extrude(skin + 2) hull() { circle(d = estop_hole + 1); polygon([[0, -(estop_hole + 1) / 2 / sqrt(2)], [-(estop_hole + 1) / 2 * sqrt(2), 0], [0, (estop_hole + 1) / 2 / sqrt(2)]]); }
    translate([-15, -RR, -1]) cube([RR, 2 * RR, skin + 4]);
}
module bulkhead_window() {   // its top edge rises 50° inward from the outer skin: no flat ceiling on the upright tail cap
    zt = bulk_z[1] + fit;
    xo = ray_to_margin([0, 0, zt], [-1, 0, 0], 0)[0];   // outer skin at the window's top edge
    translate([sh_tail_x - 5, -bulk_y - fit, -1]) cube([20, 2 * (bulk_y + fit), zt + 1]);
    hull() {
        translate([xo - 1, -bulk_y - fit, -1]) cube([1, 2 * (bulk_y + fit), zt + 1]);
        translate([xo + skin + 0.8, -bulk_y - fit, -1]) cube([eps, 2 * (bulk_y + fit), zt + 1 + (skin + 1.8) * tan(50)]);   // stays within the skin: the centre rib keeps its root
    }
}
module kinect_slot() {    // the Kinect bar passes through the nose as a chin
    translate([kinect_c[0] - kinect_dims[0] / 2 - 4, -RR / 2, kinect_c[2] - 4]) cube([RR, RR, kinect_dims[2] + 6]);
}

// ---------------------------------------------------------------- panel
function panel_base(name) = name[0] == "f" ? "front" : "rear";

// ---------------------------------------------------------------- hex lightening (panels)
// For each facet, a hex prism grid runs along the axis that facet mostly faces (X, Y or Z),
// clipped to that facet's skin slab and kept `hex_border` away from its edges, the
// cap's seams and every feature.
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
    rs_frame() translate([0, 0, -50]) cylinder(r = rs_cover_r[0] + 10, h = 80);
    for (s = [-1, 1]) at_speaker(s) translate([0, 0, -20]) cylinder(d = 64, h = 60);
    translate([tx2_lens[0], -90, tx2_top_z]) cube([120, 120, 80]);                   // camera window
    translate([fan_c[0], fan_c[1] - 26, fan_c[2] - 24]) cube([120, 52, 48]);          // fan grille
    translate([estop_c[0], estop_c[1], estop_c[2] - 20]) cylinder(d = 40, h = 40);
    translate([sh_tail_x - 10, -bulk_y - 8, -1]) cube([30, 2 * bulk_y + 16, bulk_z[1] + 8]);
    if (base == "front") translate([kinect_c[0] - kinect_dims[0] / 2 - 10, -RR / 2, kinect_c[2] - 10]) cube([RR, RR, kinect_dims[2] + 20]);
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

module panel(name, kinect = with_kinect) {   // the nose and tail caps
    base = panel_base(name);
    which = base;
    up = cap_print_up(which);
    difference() {
        union() {
            intersection() { shell_skin(); region(name); }
            if (base == "front") intersection() { visor_shell(); region(name); }
            // ribs above the lip, clear of the former tabs the cap screws into. Every cut
            // into a rib is stepped 45° upward (in print), so no rib stub starts in mid-air.
            difference() {
                seam_features(name);
                stair_up(up) translate([-RR, -RR, floor_top + lip_h + 0.5 - 2 * RR]) cube(2 * RR);
                cap_tabs_clearance(which);
                if (which == "front")   // the E-stop body hangs right under the seam rib
                    stair_up(up) translate([estop_c[0] - estop_body[0] / 2 - 1, estop_c[1] - estop_body[1] / 2 - 1, estop_c[2] - 45]) cube([estop_body[0] + 2, estop_body[1] + 2, 45 - skin - fit]);
                if (which == "front")   // the TX2 PCB's right edge runs under the seam rib
                    stair_up(up) translate([prism_x[1] - 10, -RR, tx2_pcb_z - 1.5]) cube([20, RR + tx2_cy - tx2_board / 2 + 3, pcb_t + 4]);
                if (which == "front")   // the fan bracket's plate sits right behind the seam
                    stair_up(up) translate([fan_c[0] + 3, fan_c[1] - 24, tx2_top_z]) cube([8, 48, fan_c[2] + 24 - tx2_top_z]);
            }
        }
        lip_clearance();
        for (b = cap_screw_pts(which)) if (sign(b[0][1]) == (name[len(name) - 1] == "l" ? 1 : -1)) cap_screw_countersink(b);
        if (base == "front") { visor_prism(); camera_window(); camera_tunnel(); fan_grille(); if (kinect) kinect_slot(); else light_slot(); }
        if (name == (estop_c[1] > 0 ? "front_l" : "front_r")) estop_cap_hole();
        if (base == "rear")  { bulkhead_window(); if (!hex_lighten) rake_exhaust(); }
        if (hex_lighten) panel_hex_cuts(name);
    }
}
