// Frame + flat panels for the middle of the body.
//
// Between X = prism_x[0] (−100) and prism_x[1] (68) the body has a constant
// cross-section, so every face is a flat rectangle. That stretch is built as:
//   - front and rear formers: flat 4 mm rings 8 mm deep inside the skin, in two
//     halves, bolted to the floor, with an L seat under the panel ends;
//   - longerons: the shoulder-1 strip on each side (chine → shoulder break), a
//     fixed panel with flanges along both long edges, screwed to both formers;
//   - top plate: the plateau strip from the lidar well to the nose, 4 screws;
//   - removable flat panels, printed outer face down:
//       lower (base → chine): floor-lip hook tongues + 2 magnets into the
//         longeron's lower flange (the left one is the charge door);
//       upper (shoulder break → top): 2 magnets into the longeron's upper flange
//         and 2 into the top plate's side flange.
// Magnets (Ø10 × 2) sit in the frame flanges. With panel_magnets = true (default)
// the panels carry a second magnet each, in a 1 mm boss on the inner face (1.2 mm
// of skin stays behind it): frame magnets N side out, panel magnets S side out.
// With panel_magnets = false they carry a Ø10 × 1 steel disc instead.
// The nose and tail stay as multi-facet caps (parts/panels.scad), screwed to the
// formers with countersunk M3s from outside.
//
// The cross-section is built in 2D, (u, v) = (|Y|, Z) for the left half, and
// mirrored for the right. Panels meet at mitres on the crease bisectors.

prism_x = [seam_rear_x, seam_front_x];
former_t = 4;        // former thickness along X
former_d = 8;        // former band depth inside the skin
seat_w = 12;         // L-seat width (along X) under the panel ends
flange_l = 14;       // longeron / top-plate flange length along the facet (fits a Ø10.25 pocket with walls)
flange_t = 3;        // flange thickness
mitre_gap = 0.3;     // gap at each panel mitre
panel_magnets = true; // true: magnet pairs; false: frame magnets + steel discs on the panels
steel_t = 1;         // gap behind the panel at a flange: the steel disc, or the panel-magnet boss
d_seat = skin + fit;                 // depth of a seat face behind a panel
d_flange = skin + fit + steel_t;     // flange face depth (leaves room for the disc)
tpu_groove = [2.2, 1.2];             // groove for the TPU seat strip (width, depth)
tpu_bead = [1.9, 1.6];               // printed TPU strip (width, height): stands ~0.4 proud

// ---------------------------------------------------------------- 2D cross-section
PROF = [[sh_base_w, sh_base_z], [sh_chine_w, sh_chine_z], [sh_mid_w, sh_mid_z], [sh_top_w, sh_top_z]];
_C = [0, (sh_base_z + sh_top_z) / 2];
function _u2(a) = a / norm(a);
function _seg(k) = k < 3 ? [PROF[k], PROF[k + 1]] : [PROF[3], [0, sh_top_z]];          // facet k: 0 lower, 1 longeron, 2 upper, 3 top
function fdir(k) = _u2(_seg(k)[1] - _seg(k)[0]);
function fnrm(k) = let(d = fdir(k), n = [d[1], -d[0]]) (n * (_seg(k)[0] - _C) > 0) ? n : -n;   // outward
function _off(k, s) = [fnrm(k), fnrm(k) * _seg(k)[0] - s];                              // line n·X = c at depth s
function _lx(a, b) = let(det = a[0][0] * b[0][1] - a[0][1] * b[0][0])
    [(a[1] * b[0][1] - a[0][1] * b[1]) / det, (a[0][0] * b[1] - a[1] * b[0][0]) / det];
// vertex j at depth s: j = 0 bottom (z = base), 1..3 creases, 4 top centre (u = 0)
function iv(j, s) =
    j == 0 ? _lx(_off(0, s), [[0, 1], sh_base_z])
  : j == 4 ? [0, sh_top_z - s]
  : _lx(_off(j - 1, s), _off(j, s));
// quad of facet k between depths s0..s1, its ends pulled back by g at creases
function fquad(k, s0, s1, g0 = 0, g1 = 0) =
    let(d = fdir(k))
    [iv(k, s0) + d * g0, iv(k + 1, s0) - d * g1, iv(k + 1, s1) - d * g1, iv(k, s1) + d * g0];
// strip along facet k next to crease j (j = k or k + 1), depths s0..s1, length L from the crease
function flange2d(k, j, s0, s1, L) =
    let(d = (j == k) ? fdir(k) : -fdir(k), a = iv(j, s0), b = iv(j, s1))
    [a, a + d * L, b + d * L, b];

// 2D (u, v) → 3D at x, on side s (+1 left, −1 right)
function p3(p, x, s) = [x, s * p[0], p[1]];
module ext2d(x0, x1, s) {   // extrude a 2D (u, v) child from x0 to x1 on side s
    mirror([0, s > 0 ? 0 : 1, 0]) translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(x1 - x0) children();
}

// ---------------------------------------------------------------- shared helpers
module steel_disc_mark(p, n) {   // a 0.4 mm recess ring on the inner face showing where to glue the steel disc
    translate(p) orient(n) translate([0, 0, -0.01]) difference() { cylinder(d = 11, h = 0.4); cylinder(d = 10.2, h = 1); }
}
// the panel-side magnet: a Ø14 boss steel_t tall on the inner face, pocket opening inward
module panel_magnet_boss(p, n) translate(p) orient(n) translate([0, 0, -steel_t]) cylinder(d = 14, h = steel_t + 0.01);
module panel_magnet_pocket(p, n) translate(p) orient(n) translate([0, 0, -steel_t]) mirror([0, 0, 1]) magnet_pocket();   // S side out
// a magnet pocket in a flange face at 2D point q (on the flange's outer face), opening outward along facet k's normal
module flange_magnet(q, k, x, s) {
    n = fnrm(k);
    translate(p3(q, x, s)) orient([0, s * n[0], n[1]]) magnet_pocket();   // N side out (see README)
}

// ---------------------------------------------------------------- formers
// ring band 2D: every facet between depths d_seat .. d_seat + former_d (one half)
module former_band2d() { for (k = [0 : 3]) polygon(fquad(k, d_seat, d_seat + former_d)); }
// one foot per half, inside the floor lip, bolted down (nut under the floor)
function former_foot(which, s) =
    let(x = which == "front" ? prism_x[1] - former_t / 2 : prism_x[0] + former_t / 2, q = iv(0, d_seat + lip_w + 5.5))
    [x, s * q[0], floor_top];
function former_feet_all() = [for (w = ["front", "rear"], s = [-1, 1]) former_foot(w, s)];

module former_half(which, s) {   // which: "front" | "rear"; s: +1 left / −1 right
    x0 = which == "front" ? prism_x[1] - former_t : prism_x[0];
    seat_x0 = which == "front" ? prism_x[1] - seat_w : prism_x[0];
    f = former_foot(which, s);
    difference() {
        union() {
            difference() {
                union() {
                    ext2d(x0, x0 + former_t, s) former_band2d();
                    // L seat under the panel ends, tapering 45° into the band so it prints unsupported
                    for (k = [0 : 3]) hull() {
                        ext2d(which == "front" ? seat_x0 : seat_x0 + seat_w - 2, which == "front" ? seat_x0 + 2 : seat_x0 + seat_w, s)
                            polygon(fquad(k, d_seat, d_seat + 2.5));
                        ext2d(x0, x0 + former_t, s) polygon(fquad(k, d_seat, d_seat + former_d));
                    }
                }
                translate([-RR, -RR, -RR]) cube([2 * RR, 2 * RR, RR + floor_top + lip_h + 0.5]);   // stay above the floor lip
            }
            // foot down inside the lip to the floor (trimmed to the lip's inner face: at the
            // rear the tail chamfer pulls the lip inward)
            // (full seat length in X, so it stands on the bed in the print orientation)
            intersection() { shell_inset(skin + fit + lip_w + hook_reach + fit); hull() {   // clear of the lower panels' hook tongues
                translate([seat_x0, f[1] - 4, floor_top]) cube([seat_w, 8, 1]);
                translate([seat_x0, f[1] - 4 - s * 2, floor_top + lip_h + 4]) cube([seat_w, 8, 1]);   // leans inward, away from the lip
            } }
            for (b = cap_screw_pts(which)) if (sign(b[0][1]) == s) former_cap_tab(b, which);
            for (j = longeron_joints(which)) if (sign(j[1]) == s) former_joint_pad(j);
            for (p = top_screws(which)) if (sign(p[1]) == s)
                translate([seat_x0, p[1] - 4, sh_top_z - skin - fit - 10]) cube([p[0] + 2 - seat_x0, 8, 10]);   // top-plate screw boss, down to the seat end (stands on the bed when printed)
            if (which == "front" && s == sign(estop_c[1])) estop_shelf();
        }
        translate([-RR, s > 0 ? -2 * RR : 0, -RR]) cube(2 * RR);   // only this half (front halves meet at Y = 0)
        // TPU seat groove round the L seat
        ext2d(seat_x0 + seat_w / 2 - tpu_groove[0] / 2, seat_x0 + seat_w / 2 + tpu_groove[0] / 2, s)
            for (k = [0 : 3]) polygon(fquad(k, d_seat - 0.01, d_seat + tpu_groove[1]));
        translate([f[0], f[1], floor_top - 1]) cylinder(d = m3_clear, h = 30);                         // foot screw
        for (j = longeron_joints(which)) if (sign(j[1]) == s) translate([j[0], j[1], j[2]]) rotate([0, 90, 0]) cylinder(d = m3_clear, h = 40, center = true);
        for (p = top_screws(which)) if (sign(p[1]) == s) translate([p[0], p[1], sh_top_z - 30]) cylinder(d = m3_tap, h = 30);
        for (b = cap_screw_pts(which)) if (sign(b[0][1]) == s) cap_screw_hole(b, m3_tap);
        if (which == "front" && s == sign(estop_c[1])) estop_shelf_hole();
        former_keepouts(which, s);
    }
}
// a solid pad on the former round a longeron screw, so the clearance hole has material round it
module former_joint_pad(j) translate([j[0], j[1], j[2]]) rotate([0, 90, 0]) cylinder(d = 7, h = former_t, center = true);   // r 3.5 at 6.65 deep: clears the longeron skin
module former_keepouts(which, s) {
    if (which == "front") {
        // the 40 mm intake fan (right of the camera)
        translate([fan_c[0] - 11, fan_c[1] - 21, fan_c[2] - 21]) cube([13, 42, 42]);
        // TX2 PCB edge on the right (a local notch; the band's outer 3 mm stays)
        translate([prism_x[1] - 30, -(sh_chine_w - d_seat - 3), tx2_pcb_z - 1.5]) cube([40, 12, pcb_t + 4]);
        // the cables that run back along the left wall (outer 3 mm of the band stays)
        if (s > 0) translate([prism_x[1] - 30, 60, 74]) cube([40, sh_chine_w - d_seat - 3 - 60, 18]);
    }
}

// ---------------------------------------------------------------- longeron (shoulder-1 strip, fixed)
// a flange root: joins the strip's inner face (on the strip's own side of crease j, toward
// direction t along the strip) to a flange lying behind the neighbouring facet k
module flange_root(j, k, t) {
    f = flange2d(k, j, d_flange, d_flange + flange_t, flange_l);
    polygon(f);
    hull() { polygon([iv(j, skin - 0.6) + t * 8, iv(j, skin - 0.6) + t * 1, f[0], f[3]]); }
}
// keep a strip's 2D shape on the inner side of its own outer plane (facet k)
module inside_of(k) intersection() { children(); polygon(fquad(k, 0, 60, -40, -40)); }
// closing (grow then shrink) fills the thin V notches left where a flange root meets the
// strip's inner face: they were slits along the whole part and did nothing
module close2d(r = 0.8) offset(r = -r) offset(r = r) children();
module longeron2d() {
    inside_of(1) close2d() {
        polygon(fquad(1, 0, skin, mitre_gap / 2, mitre_gap / 2));
        flange_root(1, 0, fdir(1));     // lower flange behind the lower panel
        flange_root(2, 2, -fdir(1));    // upper flange behind the upper panel
    }
}
long_mag_x = [-50, 30];
flange_x = [prism_x[0] + seat_w + fit, prism_x[1] - seat_w - fit];   // flanges stop short of the formers' seats
function _fl_face(k, j, along) = iv(j, d_flange) + ((j == k) ? fdir(k) : -fdir(k)) * along;   // on a flange's outer face
// longeron ↔ former screws: M3 along X through the former into a boss on the longeron's inner side
function longeron_joints(which) =
    let(x = which == "front" ? prism_x[1] - former_t / 2 : prism_x[0] + former_t / 2,
        q = (iv(1, d_seat + 4) + iv(2, d_seat + 4)) / 2)
    [for (s = [-1, 1]) [x, s * q[0], q[1]]];
module longeron(s) {
    qi = (iv(1, skin - 0.3) + iv(2, skin - 0.3)) / 2;   // on the longeron's inner face, mid-strip
    difference() {
        union() {
            ext2d(prism_x[0], prism_x[1], s) inside_of(1) polygon(fquad(1, 0, skin, mitre_gap / 2, mitre_gap / 2));
            ext2d(flange_x[0], flange_x[1], s) longeron2d();
            for (w = ["front", "rear"], j = longeron_joints(w)) if (sign(j[1]) == s) {
                xa = w == "front" ? flange_x[1] - 10 : flange_x[0];   // boss just past the former's seat
                hull() {
                    translate([xa, j[1], j[2]]) rotate([0, 90, 0]) cylinder(d = 8, h = 10);
                    for (dx = [1.5, 8.5]) translate([xa + dx, s * qi[0], qi[1]]) sphere(r = 1.5, $fn = 12);   // stays inside the skin and the boss's X span
                }
            }
        }
        for (x = long_mag_x) {
            flange_magnet(_fl_face(0, 1, flange_l / 2), 0, x, s);
            flange_magnet(_fl_face(2, 2, flange_l / 2), 2, x, s);
        }
        // M3 × 20 pilot: from the far end of the boss to the former face
        for (w = ["front", "rear"], j = longeron_joints(w)) if (sign(j[1]) == s)
            let(xa = w == "front" ? flange_x[1] - 10 : flange_x[0], xb = w == "front" ? prism_x[1] : prism_x[0])
                translate([min(xa, xb) - 1, j[1], j[2]]) rotate([0, 90, 0]) cylinder(d = m3_tap, h = abs(xb - xa) + 12);
    }
}

// ---------------------------------------------------------------- top plate (screwed)
top_x = prism_x;   // the lid runs former to former; the lidar hat sits on it
function top_screws(which) =   // rear ones outside the hat's footprint, so the lid unit lifts off without taking the hat off
    which == "front" ? [for (s = [-1, 1]) [prism_x[1] - former_t / 2, s * 25, sh_top_z - skin - 6]]
  : [for (s = [-1, 1]) [prism_x[0] + former_t / 2, s * 47.5, sh_top_z - skin - 6]];
module top_plate2d() {
    for (s = [-1, 1]) mirror([s > 0 ? 0 : 1, 0]) inside_of(3) close2d() {
        polygon(fquad(3, 0, skin, mitre_gap / 2, 0));
        flange_root(3, 2, fdir(3));     // side flange behind the upper panel's top edge
    }
}
top_mag_x = [0, 45];
module top_plate() {
    difference() {
        union() {
            translate([top_x[0], 0, 0]) rotate([90, 0, 90]) linear_extrude(top_x[1] - top_x[0])
                for (s = [-1, 1]) mirror([s > 0 ? 0 : 1, 0]) inside_of(3) polygon(fquad(3, 0, skin, mitre_gap / 2, 0));
            translate([flange_x[0], 0, 0]) rotate([90, 0, 90]) linear_extrude(flange_x[1] - flange_x[0]) top_plate2d();
        }
        for (x = top_mag_x, s = [-1, 1]) flange_magnet(_fl_face(2, 3, flange_l / 2), 2, x, s);
        for (w = ["front", "rear"], p = top_screws(w)) translate([p[0], p[1], sh_top_z - skin - 1]) {
            cylinder(d = m3_clear, h = 10);
            translate([0, 0, skin + 1 - 1.7]) cylinder(d1 = m3_clear, d2 = 6.4, h = 1.7 + eps);   // countersink
        }
        hat_plate_cuts();
        respeaker_plate_cuts();
    }
}
// ---------------------------------------------------------------- removable flat panels
// lower: base → chine; upper: shoulder break → top
module lower2d() polygon(fquad(0, 0, skin, 0, mitre_gap / 2));
module upper2d() polygon(fquad(2, 0, skin, mitre_gap / 2, mitre_gap / 2));
function panel_steel_pts(kind) =   // [x, 2D point on the panel's inner face, facet]
    let(o = function(k, j) _fl_face(k, j, flange_l / 2) + fnrm(k) * (fit + steel_t))
    kind == "lower" ? [for (x = long_mag_x) [x, o(0, 1), 0]]
  : concat([for (x = long_mag_x) [x, o(2, 2), 2]], [for (x = top_mag_x) [x, o(2, 3), 2]]);
module flat_panel(kind, s) {   // kind: "lower" | "upper"
    hook_tongues(kind == "lower" ? (s > 0 ? hooks_left : hooks_right) : []);
    difference() {
        union() {
            ext2d(prism_x[0], prism_x[1], s) if (kind == "lower") lower2d(); else upper2d();
            if (panel_magnets)
                for (p = panel_steel_pts(kind)) let(n = fnrm(p[2])) panel_magnet_boss(p3(p[1], p[0], s), [0, s * n[0], n[1]]);
        }
        // the TX2 rear-left tower region etc. never reach the skin; only cut-outs here
        if (kind == "lower") speaker_grille(s);
        if (kind == "upper") shoulder_vents(s);
        lip_clearance();
        // steel-disc locating rings on the inner face
        for (p = panel_steel_pts(kind)) let(n = fnrm(p[2]), q = p3(p[1], p[0], s), m = [0, s * n[0], n[1]]) {
            if (panel_magnets) panel_magnet_pocket(q, m); else steel_disc_mark(q, m);
        }
    }
}

// ---------------------------------------------------------------- cap screws (nose / tail → formers)
// Countersunk M3 from outside through the cap skin into a tab of the former that
// reaches 8 mm under the cap. [point on the outer skin, outward normal]
// The nose and tail facets cut into the prism right next to the seams, so the points
// are searched on the real outer surface, 4–7 mm past the seam: for each side, one
// low (z 30–80, walking down the side) and one high (z ≥ 96, walking down the side
// and across the top), each where the countersink rim sits furthest inside a single
// facet and its tab stays off the longeron screw.
cap_rim_r = 3.5;   // countersink rim radius + margin
function _surf_y(P, x, z, s) =   // outer surface Y on side s at (x, z)
    s * min([for (p = P) if (s * p[0][1] > 1e-6) (p[1] - p[0][0] * x - p[0][2] * z) / (s * p[0][1])]);
function _surf_z(P, x, y) =      // outer surface Z (from above) at (x, y)
    min([for (p = P) if (p[0][2] > 1e-6) (p[1] - p[0][0] * x - p[0][1] * y) / p[0][2]]);
function _active(P, q) = let(m = [for (p = P) abs(p[1] - p[0] * q)]) search(min(m), m)[0];
function _face_margin(P, q, i) = min([for (j = [0 : len(P) - 1]) if (j != i) P[j][1] - P[j][0] * q]);
// a cap tab (14 × 14) must stay off the longeron screw: its head and driver path run along X at the joint
// The front tabs also stay off the fan bracket's plate (Y fan_c ± 22, up to z ≈ 117).
function _clear_of_fan(which, q) = which != "front" || abs(q[1] - fan_c[1]) >= 22 + 9;
function _clear_of_longeron(which, q) = min([for (j = longeron_joints(which)) max(abs(q[1] - j[1]), abs(q[2] - j[2]))]) >= 10.5;
function _surface_pts(which, s, high) =
    let(P = shell_planes(), x0 = which == "front" ? prism_x[1] : prism_x[0], dx = which == "front" ? 1 : -1)
    [for (o = [4 : 0.5 : 7]) let(x = x0 + dx * o) each concat(
        [for (z = high ? [96 : 2 : 136] : [30 : 2 : 80]) [x, _surf_y(P, x, z, s), z]],
        high ? [for (y = which == "front" ? [10 : 2 : 90] : [50 : 2 : 90]) let(z = _surf_z(P, x, s * y)) if (z >= 96) [x, s * y, z]] : [])];
function _cap_candidates(which, s, high) = let(P = shell_planes())
    [for (q = _surface_pts(which, s, high)) let(i = _active(P, q), m = _face_margin(P, q, i))
        if (m >= cap_rim_r && _clear_of_longeron(which, q) && _clear_of_fan(which, q)) [m, q, P[i][0]]];
function _best(c) = let(m = [for (e = c) e[0]], k = search(max(m), m)[0]) [c[k][1], c[k][2]];
function cap_screw_pts(which) = [for (s = [-1, 1], high = [false, true]) _best(_cap_candidates(which, s, high))];
module former_cap_tab(b, which) {
    xs = which == "front" ? [prism_x[1] - eps, prism_x[1] + 10] : [prism_x[0] - 10, prism_x[0] + eps];
    intersection() {
        difference() {
            shell_inset(skin + fit);
            shell_inset(skin + fit + 6);
        }
        translate([xs[0], b[0][1] - 7, b[0][2] - 7]) cube([xs[1] - xs[0], 14, 14]);
    }
}
module cap_tabs_keepout(which) {   // the former tabs (and the E-stop shelf) grown by the fit gap
    for (b = cap_screw_pts(which)) minkowski() { former_cap_tab(b, which); cube(2 * fit, center = true); }
    if (which == "front") minkowski() { estop_shelf(); cube(2 * fit, center = true); }
}
// E-stop shelf: a plate right under the nose cap's top skin, cantilevered forward from the
// front former (left half) with a gusset beside the switch body. The E-stop clamps cap
// skin + shelf (≈ 5.7 mm). It's a vertical wall when the former prints (former face down).
estop_shelf_z = sh_top_z - skin - fit;   // shelf top
module estop_shelf() {
    y0 = rib_t + fit + 0.5;   // clear of the nose caps' centre seam rib
    yg = estop_c[1] - estop_body[1] / 2 - 1.5 - 3;   // gusset just inboard of the switch body
    intersection() {
        union() {
            translate([prism_x[1] - former_t, y0, estop_shelf_z - estop_shelf_t]) cube([estop_c[0] + 18 - (prism_x[1] - former_t), estop_c[1] + 22 - y0, estop_shelf_t]);
            hull() {
                translate([prism_x[1] - former_t, yg, estop_shelf_z - 24]) cube([former_t, 3, 24]);
                translate([prism_x[1] - former_t, yg, estop_shelf_z - estop_shelf_t]) cube([estop_c[0] + 10 - (prism_x[1] - former_t), 3, estop_shelf_t]);
            }
        }
        shell_inset(skin + fit);
    }
}
module estop_shelf_hole() translate([estop_c[0], estop_c[1], estop_shelf_z - estop_shelf_t - 1]) {
    r = estop_hole / 2;
    // teardrop toward +X (up while the former prints), tip clipped
    intersection() {
        linear_extrude(estop_shelf_t + 2) hull() { circle(r = r); polygon([[0, -r / sqrt(2)], [r * sqrt(2), 0], [0, r / sqrt(2)]]); }
        translate([-RR, -RR, -1]) cube([RR + r + 2.5, 2 * RR, estop_shelf_t + 4]);
    }
    translate([-1.6, estop_hole / 2 - 1, 0]) cube([3.2, 3, estop_shelf_t + 2]);   // anti-rotation notch (+Y)
}
module cap_tabs_clearance(which) stair_up(cap_print_up(which)) cap_tabs_keepout(which);   // the cap's own ribs keep clear of the tabs
// "up" while a cap prints: the nose caps print upside down, the tail caps upright
function cap_print_up(which) = which == "front" ? [-1, 0, 0] : [1, 0, 0];   // caps print face-down
// Grow a cutter upward (print direction `up`) in a 45° staircase, removing only what
// is deeper than the skin by more than its height: a rib stub left above the cut
// then leans on the skin instead of starting in mid-air.
module stair_up(up, n = rib_depth + 1) {
    children();
    for (i = [1 : n]) intersection() { translate(up * i) children(); shell_inset(skin + i); }
}
module cap_screw_hole(b, d) translate(b[0] + b[1]) orient(-b[1]) cylinder(d = d, h = 15);
module cap_screw_countersink(b) {
    translate(b[0] + b[1] * 0.01) orient(-b[1]) {
        translate([0, 0, -0.01]) cylinder(d1 = 6.4, d2 = m3_clear, h = 1.7);
        cylinder(d = m3_clear, h = 20);
    }
}

// ---------------------------------------------------------------- TPU seat strips
// One strip per facet per former seat groove; printed in TPU, pressed into the grooves
function tpu_strip_lengths() =
    [for (w = ["front", "rear"], s = [-1, 1], k = [0 : 3]) if (!(w == "rear" && k == 3) && !(k == 3 && s < 0))
        norm(iv(k + 1, d_seat) - iv(k, d_seat)) * (k == 3 ? 2 : 1) - 4];
module tpu_strips() {
    L = tpu_strip_lengths();
    for (i = [0 : len(L) - 1]) translate([0, i * (tpu_bead[0] + 4), 0]) cube([min(L[i], bed_use[0] - 4), tpu_bead[0], tpu_bead[1]]);
}

// ---------------------------------------------------------------- print orientations
module above_bed() intersection() { children(); translate([-500, -500, 0]) cube(1000); }
// formers: the seat ring's free edge on the bed, the band on top
module former_print(which, s) {
    if (which == "front") translate([0, 0, -(prism_x[1] - seat_w)]) rotate([0, -90, 0]) former_half("front", s);
    else translate([0, 0, prism_x[0] + seat_w]) rotate([0, 90, 0]) former_half("rear", s);
}
// flat panels: outer face of profile facet k on the bed
module on_face(k, s) {
    n = fnrm(k);
    phi = atan2(n[1], s * n[0]);              // the facet normal's angle in the YZ plane
    c = n * _seg(k)[0];                       // outer face: n·(u, v) = c
    translate([0, 0, c]) rotate([-90 - phi, 0, 0]) children();
}
module flat_panel_print(kind, s) on_face(kind == "lower" ? 0 : 2, s) flat_panel(kind, s);
// Longerons stand on edge: the cross-section turns by long_tilt so the strip is near
// vertical and both flanges are steeper than 45°. long_tilt centres the facets'
// directions in the 45°..135° band: the lower flange, strip and upper flange run at
// about 86°, 121° and 149° as installed, so turning by −27.3° gives ≈59°, 94°, 122°.
// The lowest 0.6 mm of the lower flange's tip is trimmed flat as the bed contact.
long_tilt = 27.3;
function _rz(p, a) = p[0] * sin(a) + p[1] * cos(a);   // Z of a 2D (u, v) point after rotating by a
module longeron_print(s) {
    a = -long_tilt;
    pts = concat(flange2d(0, 1, d_flange, d_flange + flange_t, flange_l), flange2d(2, 2, d_flange, d_flange + flange_t, flange_l), fquad(1, 0, skin, 0, 0));
    above_bed() translate([0, 0, -min([for (p = pts) _rz(p, a)]) - 0.6]) rotate([s * a, 0, 0]) longeron(s);
}
// top plate: standing on a side flange's edge, plate vertical, flanges at ≈59° / 121°
module top_plate_print() {
    umax = max([for (q = flange2d(2, 3, d_flange, d_flange + flange_t, flange_l)) q[0]]);
    above_bed() translate([0, 0, umax - 0.6]) rotate([-90, 0, 0]) top_plate();
}
