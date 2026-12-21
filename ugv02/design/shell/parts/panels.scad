// The nose and tail caps (two halves each, screwed to the formers of
// parts/frame.scad) and their cut-outs, plus the ReSpeaker mount. Each cap is
// shell skin ∩ region, plus seam ribs. Modelled in deck coordinates as assembled.

// ReSpeaker on a faceted pod on the nose, tilted 45° (facing forward-up), left of
// centre to stay clear of the TX2 camera's view. Its USB / 3.5 mm edge faces
// forward-down, so down-angle plugs drop through a slot straight into the nose.
rs_tilt = 45;  rs_yaw = 180;  rs_pod_r = 38;  rs_pod_depth = 34;
rs_aim = [30, 124];                                        // Y, Z of the pod centre
rs_surf = ray_to_margin([60, rs_aim[0], rs_aim[1]], [1, 0, 0], 0);
rs_n = [sin(rs_tilt), 0, cos(rs_tilt)];
rs_C = rs_surf + rs_n * 6;                                 // PCB top centre, 6 mm proud of the skin
module rs_frame() translate(rs_C) rotate([0, rs_tilt, 0]) rotate(rs_yaw) children();
cam_hfov = 56;  cam_vfov = 36;        // camera window cone (deg); widen if the image vignettes
well_hole = [[well_x[0] - 1.5, well_x[1] + 1.5], [-well_y - 1.5, well_y + 1.5]];

// ---------------------------------------------------------------- cut-outs
// FOV pyramid from the lens forward, clipped just above the PCB plane (the board blocks
// below it). The clip rises 50° outward through the skin, so its edge isn't a flat ceiling
// when the nose cap prints upside down, and it stays clear of the Kinect chin slot below.
cam_clip_x = ray_to_margin(tx2_lens, [1, 0, 0], 0)[0];   // where the lens axis meets the outer skin
module camera_window() {
    L = 160; h = L * tan(cam_hfov / 2); v = L * tan(cam_vfov / 2);
    intersection() {
    translate([cam_clip_x, 0, tx2_top_z + 10]) rotate([0, 50, 0]) translate([-RR, -RR, 0]) cube(2 * RR);
    translate(tx2_lens) polyhedron(
        points = [[0, 0, 0], [L, -h, -v], [L, h, -v], [L, h, v], [L, -h, v]],
        faces = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [1, 2, 3, 4]]);
    }
}
// Everything behind the camera opening, out to rib depth: the window cone narrows
// toward the lens, so on its own it leaves seam ribs hanging inside the hole. The
// tunnel rises 45° as it goes in, so its floor is no flat ceiling on the upside-down cap.
module camera_tunnel() {
    hull() for (d = [0, skin + rib_depth + 3]) translate([-d, 0, d]) intersection() { camera_window(); shell_skin(); }
}
module fan_grille() {
    // vertical slots: the bars between them follow the skin, so nothing hangs when the cap prints upside down
    for (dy = [-15 : 6 : 15]) translate([fan_c[0] + 8, fan_c[1] + dy - 1.6, fan_c[2] - 11]) cube([60, 3.2, 28]);   // starts above the Kinect slot (z 78), so the skin between keeps a side root
}
// ---------------------------------------------------------------- ReSpeaker mount
// A separate printed part: the faceted pod minus the shell, so its underside sits
// exactly on the nose facets. It holds the board (pocket, header-pin slots, cable
// slot, M2 holes for the cover screws) and is fixed with 3 M3 screws from inside
// the front panel, self-tapping into the mount where it is thick enough.
function _Ry(a) = [[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]];
function _Rz(a) = [[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]];
function rs_w(p) = rs_C + _Ry(rs_tilt) * (_Rz(rs_yaw) * p);                 // pod frame → deck frame
function rs_surf_z(x, y, z = -40) = (z < 0 && shell_margin(rs_w([x, y, z])) > 0) ? rs_surf_z(x, y, z + 0.25) : z;
// [x, y] in the pod frame: the mount is ≥ 7.5 mm thick here and clear of the board's M2
// holes, the header-pin slots and the cable slot
rs_attach = [[27, 0], [-19.05, -11], [-7.5, -28]];
rs_recess = 4;   // clearance under the board for its bottom-side parts (header pins get their own slots)
module rs_pod() {
    rs_frame() hull() {
        translate([0, 0, -3]) rotate(22.5) cylinder(r = rs_pod_r, h = 3, $fn = 8);
        translate([0, 0, -rs_pod_depth]) rotate(22.5) cylinder(r = rs_pod_r - 12, h = 0.1, $fn = 8);
    }
}
module rs_through_cuts() {   // openings that go through the mount AND the panel skin under it
    rs_frame() {
        for (s = [-1, 1]) translate([-5, s * 21.6 - 2, -12]) cube([22, 4, 12]);             // header pins
        translate([-rs_d / 2 - 20, -16, -60]) cube([26, 32, 62]);                           // plug / cable slot into the nose
        translate([0, 0, -60]) cylinder(r = 14, h = 51);                                    // vent + cable access under the board
    }
}
module respeaker_mount() {
    difference() {
        rs_pod();
        shell_outer();
        rs_through_cuts();
        rs_frame() {
            translate([0, 0, -rs_pcb_t]) cylinder(d = rs_d + 0.6, h = 10);                   // board pocket
            translate([0, 0, -rs_pcb_t - rs_recess]) cylinder(r = 32, h = rs_recess + eps); // room under the board
            for (h = rs_holes) translate([h[0], h[1], -30]) cylinder(d = 1.7, h = 30);      // M2 self-tap (cover screws)
            for (a = rs_attach) translate([a[0], a[1], -40]) cylinder(d = m3_tap, h = 40 + rs_surf_z(a[0], a[1]) + 7);   // M3 from inside
        }
    }
    // bosses round the M2 holes, each with a spoke out to the solid rim: where the nose
    // surface comes close under the board the recess reaches it, and a bare boss would
    // stand loose on the panel instead of being part of the mount
    difference() { rs_frame() for (h = rs_holes) difference() {
        hull() {
            translate([h[0], h[1], -rs_pcb_t - rs_recess - eps]) cylinder(d = 6, h = rs_recess + eps);
            translate([h[0] / norm(h) * 33.5, h[1] / norm(h) * 33.5, -rs_pcb_t - rs_recess - eps]) cylinder(d = 4, h = rs_recess + eps);
        }
        translate([h[0], h[1], -30]) cylinder(d = 1.7, h = 40);
    } shell_outer(); }   // trimmed to the nose surface like the rest of the mount
}
module respeaker_mount_print() {   // top face on the bed, the conforming underside up
    rotate([180, 0, 0]) rotate(-rs_yaw) rotate([0, -rs_tilt, 0]) translate(-rs_C) respeaker_mount();
}
module respeaker_panel_cuts() {    // in the front panel: the through-openings + M3 clearance holes
    rs_through_cuts();
    rs_frame() for (a = rs_attach) translate([a[0], a[1], -40]) cylinder(d = m3_clear, h = 40 + rs_surf_z(a[0], a[1]) + 0.5);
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
                hull() {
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
    for (z = [88 : 7 : 145], y = [[14, 40], [-54, -44]]) translate([sh_tail_x - 5, y[0], z]) cube([30, y[1] - y[0], 3]);
}
module estop_opening() {
    translate([sh_tail_x - 20, estop_c[1], estop_c[2]]) rotate([0, 90, 0]) cylinder(d = 46, h = estop_c[0] - 0.5 - (sh_tail_x - 20));
    // The opening dips into the bulkhead window, which would leave a loose sliver of
    // skin between them and the centre seam: clear that strip too
    translate([sh_tail_x - 20, estop_c[1], bulk_z[1] - 1]) cube([estop_c[0] - 0.5 - (sh_tail_x - 20), -estop_c[1] + 1, estop_c[2] - 46 / 2 - bulk_z[1] + 8]);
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
module mast_opening() {   // the sunken lidar well passes through the plateau here
    translate([well_hole[0][0], well_hole[1][0], well_floor[0] - 1])
        cube([well_hole[0][1] - well_hole[0][0], well_hole[1][1] - well_hole[1][0], 60]);
    // room for the lidar's plug, which hangs below the well floor
    translate([lidar_xc + lidar_conn[0][0] - 3, lidar_conn[1][0] - 2, lidar_mount_z - lidar_conn_drop - 3])
        cube([lidar_conn[0][1] - lidar_conn[0][0] + 6, lidar_conn[1][1] - lidar_conn[1][0] + 4, 20]);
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
    rs_frame() translate([0, 0, -50]) cylinder(r = rs_pod_r + 10, h = 80);
    for (s = [-1, 1]) at_speaker(s) translate([0, 0, -20]) cylinder(d = 64, h = 60);
    translate([tx2_lens[0], -90, tx2_top_z]) cube([120, 120, 80]);                   // camera window
    translate([fan_c[0], fan_c[1] - 26, fan_c[2] - 24]) cube([120, 52, 48]);          // fan grille
    translate([sh_tail_x - 30, estop_c[1], estop_c[2]]) rotate([0, 90, 0]) cylinder(d = 60, h = 40);
    translate([well_hole[0][0] - hex_border, well_hole[1][0] - hex_border, well_floor[0] - 10])
        cube([well_hole[0][1] - well_hole[0][0] + 2 * hex_border, well_hole[1][1] - well_hole[1][0] + 2 * hex_border, 80]);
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
            // ribs above the lip, clear of the former tabs the cap screws into. Every cut
            // into a rib is stepped 45° upward (in print), so no rib stub starts in mid-air.
            difference() {
                seam_features(name);
                stair_up(up) translate([-RR, -RR, floor_top + lip_h + 0.5 - 2 * RR]) cube(2 * RR);
                cap_tabs_clearance(which);
                if (which == "front")   // the fan bracket's plate sits right behind the seam
                    stair_up(up) translate([fan_c[0] + 3, fan_c[1] - 24, tx2_top_z]) cube([8, 48, fan_c[2] + 24 - tx2_top_z]);
            }
        }
        lip_clearance();
        for (b = cap_screw_pts(which)) if (sign(b[0][1]) == (name[len(name) - 1] == "l" ? 1 : -1)) cap_screw_countersink(b);
        if (base == "front") { camera_window(); camera_tunnel(); fan_grille(); respeaker_panel_cuts(); if (kinect) kinect_slot(); }
        if (base == "rear")  { bulkhead_window(); estop_opening(); if (!hex_lighten) rake_exhaust(); mast_opening(); }
        if (hex_lighten) panel_hex_cuts(name);
    }
}
