// Panel splitting, seam ribs and magnet placement for the shell.
// Needs params.scad, lib/facets.scad and lib/magnets.scad included first.

// ---------------------------------------------------------------- geometry queries
// Distance from p to the outer skin; positive means inside. The bottom face is ignored.
function shell_margin(p) =
    let(pl = shell_planes())
    min([for (i = [1 : len(pl) - 1]) pl[i][1] - _dot(pl[i][0], p)]);

// Walk from `o` along unit direction `u` and return the last point whose margin is ≥ target
function ray_to_margin(o, u, target, t = 0) =
    (t < 400 && shell_margin(o + u * (t + 0.5)) >= target)
        ? ray_to_margin(o, u, target, t + 0.5)
        : o + u * t;

// Magnet centres sit this far inside the outer surface, so the Ø16 boss meets the skin
mag_inset = skin + seam_boss_d / 2 - 1;

// rotate +Z onto vector v
module orient(v) {
    u = _unit(v);
    rotate([0, acos(u[2]), atan2(u[1], u[0])]) children();
}

// ---------------------------------------------------------------- regions
// Each region is a union of boxes, grown by g; a negative g shrinks it. The boxes
// extend far past the shell, so the only boundaries inside the shell are seams.
RR = 400;
module box(x0, x1, y0, y1, z0, z1, g = 0)
    translate([x0 - g, y0 - g, z0 - g]) cube([x1 - x0 + 2 * g, y1 - y0 + 2 * g, z1 - z0 + 2 * g]);

module region_front(g = 0) {
    box(seam_front_x, RR, -RR, RR, -RR, RR, g);
    box(seam_front_top_x, RR, -RR, RR, seam_front_top_z, RR, g);
}
module region_rear(g = 0) box(-RR, seam_rear_x, -RR, RR, -RR, RR, g);
module region_side(s, g = 0) {   // s = +1 left, -1 right
    difference() {
        box(seam_rear_x, seam_front_x, s > 0 ? 0 : -RR, s > 0 ? RR : 0, -RR, RR, g);
        region_front(-g);
    }
}
// Panels (each fits a 175 × 155 bed): front and rear split on the centreline,
// sides split at X = seam_mid_x.
PANELS = ["front_l", "front_r", "left_r", "left_f", "right_r", "right_f", "rear_l", "rear_r"];
module region(name, g = 0) {
    if (name == "front") region_front(g);
    else if (name == "rear") region_rear(g);
    else if (name == "left") region_side(1, g);
    else if (name == "right") region_side(-1, g);
    else if (name == "front_l") intersection() { region_front(g); box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "front_r") intersection() { region_front(g); box(-RR, RR, -RR, 0, -RR, RR, g); }
    else if (name == "rear_l")  intersection() { region_rear(g);  box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "rear_r")  intersection() { region_rear(g);  box(-RR, RR, -RR, 0, -RR, RR, g); }
    else if (name == "left_r")  intersection() { region_side(1, g);  box(-RR, seam_mid_x, -RR, RR, -RR, RR, g); }
    else if (name == "left_f")  intersection() { region_side(1, g);  box(seam_mid_x, RR, -RR, RR, -RR, RR, g); }
    else if (name == "right_r") intersection() { region_side(-1, g); box(-RR, seam_mid_x, -RR, RR, -RR, RR, g); }
    else if (name == "right_f") intersection() { region_side(-1, g); box(seam_mid_x, RR, -RR, RR, -RR, RR, g); }
}

// ---------------------------------------------------------------- seams
// [normal pointing from A into B, panel A, panel B, magnet points]
// Magnets only where a panel must be stopped from lifting: the bottom edges hook
// into the floor lip, and the ribs handle alignment. 9 pairs = 18 magnets.
_fs = function(s) ray_to_margin([seam_front_x, 0, 50], _unit([0, s, 0.35]), mag_inset);
_rs = function(s) ray_to_margin([seam_rear_x, 0, 60], [0, s, 0], mag_inset);
_ms = function(s) ray_to_margin([seam_mid_x, 0, 55], [0, s, 0], mag_inset);   // between the hub plugs and the TX2 board
seams = [
    [[-1, 0, 0], "front_l", "left_f",  [_fs(1)]],     // front vs side, one pair per side
    [[-1, 0, 0], "front_r", "right_f", [_fs(-1)]],
    [[0, -1, 0], "left_r",  "right_r", [for (x = [-36, -6]) [x, 0, sh_top_z - mag_inset]]],   // spine
    [[1, 0, 0],  "rear_l",  "left_r",  [_rs(1)]],     // rear vs side
    [[1, 0, 0],  "rear_r",  "right_r", [_rs(-1)]],
    [[-1, 0, 0], "left_f",  "left_r",  [_ms(1)]],     // side mid seam
    [[-1, 0, 0], "right_f", "right_r", [_ms(-1)]],
    [[0, -1, 0], "front_l", "front_r", [[60, 0, sh_top_z - mag_inset]]],   // canopy centreline (under the plateau)
];

// +1 if `name` is panel A at seam s, -1 if it's panel B, 0 if not involved
function seam_role(s, p, name) = s[1] == name ? 1 : s[2] == name ? -1 : 0;

// ---------------------------------------------------------------- skin bands
module skin_band(depth) {   // from the inner skin surface inward by `depth`
    difference() { shell_inner(); polytope(shell_planes(), skin + depth, keep = [0]); }
}

// Seam ribs and magnet bosses for panel `name` (positive geometry)
module seam_features(name) {
    difference() {
        intersection() {
            skin_band(rib_depth);
            difference() { region(name); region(name, -rib_t); }
        }
        // no rib where the tail rake runs almost parallel to the rear seam (it would become a wall)
        translate([seam_rear_x - 10, -RR, sh_tail_wall_top_z + 10]) cube([20, 2 * RR, RR]);
    }
    for (s = seams, p = s[3]) {
        r = seam_role(s, p, name);
        if (r != 0) intersection() {
            shell_inner();
            translate(p) orient(-r * s[0]) cylinder(d = seam_boss_d, h = seam_boss_t);
        }
    }
}

// Magnet pockets for panel `name` (negative geometry). Panel A gets "N" faces.
module seam_pockets(name) {
    for (s = seams, p = s[3]) {
        r = seam_role(s, p, name);
        if (r != 0) translate(p) orient(r * s[0]) magnet_pocket(r > 0 ? "N" : "S");
    }
}

function seam_magnet_count(name) = len([for (s = seams, p = s[3]) if (seam_role(s, p, name) != 0) 1]);
